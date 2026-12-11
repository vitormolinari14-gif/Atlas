using System.Collections.ObjectModel;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Runtime.InteropServices;
using System.Windows.Interop;
using Microsoft.Win32;

namespace Atlas.Desktop;

public sealed class FileRow
{
    [JsonPropertyName("name")] public string Name { get; set; } = "";
    [JsonPropertyName("path")] public string Path { get; set; } = "";
    [JsonPropertyName("folder")] public string Folder { get; set; } = "";
    [JsonPropertyName("size")] public long Size { get; set; }
    public string SizeLabel => SizeFormatter.Format(Size);
    [JsonPropertyName("extension")] public string Extension { get; set; } = "";
    [JsonPropertyName("modified")] public string Modified { get; set; } = "";
}
public sealed class ScanData
{
    [JsonPropertyName("root")] public string Root { get; set; } = "";
    [JsonPropertyName("scanned_at")] public string ScannedAt { get; set; } = "";
    [JsonPropertyName("files")] public List<FileRow> Files { get; set; } = [];
    [JsonPropertyName("total_bytes")] public long TotalBytes { get; set; }
    [JsonPropertyName("folder_count")] public int FolderCount { get; set; }
    [JsonPropertyName("skipped_count")] public int SkippedCount { get; set; }
    [JsonPropertyName("duration_seconds")] public double DurationSeconds { get; set; }
    [JsonPropertyName("disk_total")] public long DiskTotal { get; set; }
    [JsonPropertyName("disk_free")] public long DiskFree { get; set; }
    [JsonPropertyName("errors")] public List<string> Errors { get; set; } = [];
    [JsonPropertyName("empty_folders")] public List<string> EmptyFolders { get; set; } = [];
}
public sealed class HistoryRow
{
    [JsonPropertyName("root")] public string Root { get; set; } = "";
    [JsonPropertyName("scanned_at")] public string ScannedAt { get; set; } = "";
    [JsonPropertyName("file_count")] public int FileCount { get; set; }
    [JsonPropertyName("folder_count")] public int FolderCount { get; set; }
    [JsonPropertyName("total_bytes")] public long TotalBytes { get; set; }
    [JsonPropertyName("snapshot")] public string Snapshot { get; set; } = "";
    public string TotalBytesLabel => SizeFormatter.Format(TotalBytes);
}
public static class SizeFormatter
{
    public static string Format(long value)
    {
        double n=Math.Max(0,value); string[] units=["B","KB","MB","GB","TB","PB"];
        foreach(var unit in units){if(n<1024||unit=="PB")return unit=="B"?$"{(long)n} B":$"{n:0.0} {unit}";n/=1024;}
        return $"{n:0.0} PB";
    }
}
public sealed class Bridge
{
    private readonly string _engineDirectory = Path.Combine(AppContext.BaseDirectory, "engine");
    private readonly string _script;
    private static readonly TimeSpan OperationTimeout = TimeSpan.FromMinutes(30);

    public Bridge() => _script = Path.Combine(_engineDirectory, "atlas_bridge.py");

    public async Task<JsonDocument> CallAsync(object request, CancellationToken cancellationToken = default)
    {
        var bundledEngine = Environment.GetEnvironmentVariable("ATLAS_ENGINE");
        if (string.IsNullOrWhiteSpace(bundledEngine))
            bundledEngine = Path.Combine(_engineDirectory, "atlas-engine.exe");

        var useBundledEngine = File.Exists(bundledEngine);
        if (!useBundledEngine && !File.Exists(_script))
            throw new FileNotFoundException("O motor do Atlas não foi encontrado. Reinstale o aplicativo.", _script);

        var executable = useBundledEngine
            ? bundledEngine
            : (Environment.GetEnvironmentVariable("ATLAS_PYTHON") is { Length: > 0 } configuredPython
                ? configuredPython : "python");

        var start = new ProcessStartInfo(executable)
        {
            WorkingDirectory = _engineDirectory,
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8
        };
        if (!useBundledEngine)
        {
            start.ArgumentList.Add(_script);
            start.Environment["PYTHONUTF8"] = "1";
        }

        using var process = new Process { StartInfo = start };
        try
        {
            if (!process.Start())
                throw new InvalidOperationException("Não foi possível iniciar o motor do Atlas.");
        }
        catch (System.ComponentModel.Win32Exception ex)
        {
            throw new InvalidOperationException(
                useBundledEngine
                    ? "Não foi possível iniciar o motor incluído no Atlas."
                    : "Python não foi encontrado. Instale Python 3.10 ou superior ou use a versão do Atlas com motor incluído.", ex);
        }

        var stderrTask = process.StandardError.ReadToEndAsync();
        var stdoutTask = process.StandardOutput.ReadToEndAsync();
        try
        {
            await process.StandardInput.WriteLineAsync(JsonSerializer.Serialize(request));
            await process.StandardInput.FlushAsync();
            process.StandardInput.Close();

            using var timeout = new CancellationTokenSource(OperationTimeout);
            using var linked = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, timeout.Token);
            await process.WaitForExitAsync(linked.Token);
        }
        catch (OperationCanceledException)
        {
            try { if (!process.HasExited) process.Kill(entireProcessTree: true); } catch (InvalidOperationException) { }
            if (cancellationToken.IsCancellationRequested) throw;
            throw new TimeoutException("O motor do Atlas excedeu o limite de 30 minutos e foi encerrado.");
        }
        finally
        {
            if (!process.HasExited)
            {
                try { process.Kill(entireProcessTree: true); } catch (InvalidOperationException) { }
            }
        }

        var stdout = await stdoutTask;
        var stderr = await stderrTask;
        if (process.ExitCode != 0)
            throw new InvalidOperationException(string.IsNullOrWhiteSpace(stderr)
                ? "O motor do Atlas terminou com erro."
                : $"O motor do Atlas terminou com erro (código {process.ExitCode}): {stderr.Trim()}");

        try
        {
            using var document = JsonDocument.Parse(stdout);
            var root = document.RootElement;
            if (!root.TryGetProperty("ok", out var ok) || ok.ValueKind != JsonValueKind.True)
            {
                var message = root.TryGetProperty("error", out var error) ? error.GetString() : null;
                throw new InvalidOperationException(message ?? "O motor retornou uma resposta de erro inválida.");
            }
            if (!root.TryGetProperty("data", out var data))
                throw new InvalidOperationException("O motor retornou uma resposta sem dados.");
            return JsonDocument.Parse(data.GetRawText());
        }
        catch (JsonException ex)
        {
            var detail = string.IsNullOrWhiteSpace(stderr) ? "" : $" Detalhes: {stderr.Trim()}";
            throw new InvalidOperationException("O motor retornou JSON inválido." + detail, ex);
        }
    }
}

public partial class MainWindow : Window
{
    private readonly Bridge _bridge = new();
    private readonly string _dataDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Atlas");
    private readonly ObservableCollection<FileRow> _files = [];
    private readonly ObservableCollection<HistoryRow> _history = [];
    private readonly List<string> _favorites = [];
    private ScanData? _scan;
    private List<List<FileRow>> _duplicateGroups = [];
    private string _page = "Visão geral";
    private bool _dark;
    private string _language = "auto";
    private string _statusMessage = "Pronto para analisar";
    private readonly Dictionary<DependencyObject,string> _originalText = new();
    private static bool IsDarkTheme;
    private static MainWindow? Instance;
    private static readonly string[] TilePalette = ["#0A84FF","#30D158","#FF9F0A","#BF5AF2","#FF453A","#64D2FF","#FFD60A","#AC8E68"];

    private static readonly string[] PageNames = ["Visão geral","Arquivos","Pastas","Mapa","Duplicados","Insights","Histórico","Favoritos","Ajustes"];
    private static readonly string[] Subtitles = ["Uma visão clara do espaço ocupado.","Pesquise e organize cada arquivo.","Explore a estrutura por diretório.","Descubra onde o armazenamento está concentrado.","Localize cópias idênticas com segurança.","Encontre arquivos que merecem atenção.","Acompanhe como o uso muda ao longo do tempo.","Acesse rapidamente suas pastas frequentes.","Personalize a experiência do Atlas."];

    public MainWindow()
    {
        InitializeComponent();
        Instance = this;
        CaptureOriginalText();
        Loaded += (_, _) => Navigate(_page);
        Width = Math.Min(Width, SystemParameters.WorkArea.Width * .94); Height = Math.Min(Height, SystemParameters.WorkArea.Height * .94);
        StateChanged += (_, _) => RootSurface.Margin = WindowState == WindowState.Maximized ? SystemParameters.WindowResizeBorderThickness : new Thickness(0);
        Directory.CreateDirectory(_dataDir);
        LoadLocalState();
        Localization.Configure(_language);
        ApplyTheme();
        ApplyLanguage();
        Navigate("Visão geral");
        SetStatus("Pronto para analisar");
    }

    private void LoadLocalState()
    {
        try
        {
            var path = Path.Combine(_dataDir, "settings.json");
            if (File.Exists(path))
            {
                using var doc = JsonDocument.Parse(File.ReadAllText(path));
                if (doc.RootElement.TryGetProperty("favorites", out var fav) && fav.ValueKind == JsonValueKind.Array)
                    foreach (var item in fav.EnumerateArray()) if (item.GetString() is string s) _favorites.Add(s);
                if (doc.RootElement.TryGetProperty("theme", out var theme)) _dark = theme.GetString() == "dark";
                if (doc.RootElement.TryGetProperty("language", out var language) && language.ValueKind == JsonValueKind.String) _language = language.GetString() ?? "auto";
            }
        }
        catch { }
    }

    private void SaveLocalState()
    {
        try
        {
            var path = Path.Combine(_dataDir, "settings.json");
            var obj = new { favorites = _favorites, theme = _dark ? "dark" : "light", language = _language, history_enabled = true, history_limit = 50 };
            File.WriteAllText(path, JsonSerializer.Serialize(obj, new JsonSerializerOptions { WriteIndented = true }));
        }
        catch { SetStatus("Não foi possível salvar as preferências."); }
    }

    private static string Size(long value)
    {
        double n = Math.Max(0, value);
        string[] units = ["B","KB","MB","GB","TB","PB"];
        foreach (var unit in units) { if (n < 1024 || unit == "PB") return unit == "B" ? $"{(long)n} B" : $"{n:0.0} {unit}"; n /= 1024; }
        return $"{n:0.0} PB";
    }
    private static Color ParseColor(string hex) => (Color)ColorConverter.ConvertFromString(hex);
    private static Brush PaletteBrush(string requested)
    {
        var c = requested.ToUpperInvariant();
        if (c is "#172033" or "#263249" or "#344158") return new SolidColorBrush(ParseColor(IsDarkTheme ? "#F5F5F7" : "#1D1D1F"));
        if (c is "#7B879B" or "#8792A5" or "#8290A5" or "#758198" or "#78849A" or "#86868B" or "#5F6E85" or "#F0F2FF") return new SolidColorBrush(ParseColor(IsDarkTheme ? "#98989D" : "#86868B"));
        if (c == "#FFFFFF") return new SolidColorBrush(ParseColor(IsDarkTheme ? "#F5F5F7" : "#FFFFFF"));
        if (c == "#596CFF" || c == "#0088FF") return new SolidColorBrush(ParseColor(IsDarkTheme ? "#0091FF" : "#0088FF"));
        return new SolidColorBrush(ParseColor(IsDarkTheme ? "#F5F5F7" : requested));
    }
    private static Border Card(UIElement child, Thickness? padding = null)
    {
        return new Border { Background = new SolidColorBrush(ParseColor(IsDarkTheme ? "#272729" : "#FFFFFF")), BorderBrush = new SolidColorBrush(ParseColor(IsDarkTheme ? "#3A3A3C" : "#14000000")), BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(10), Padding = padding ?? new Thickness(16), Child = child, Margin = new Thickness(0,0,0,16), Effect = new System.Windows.Media.Effects.DropShadowEffect { BlurRadius=IsDarkTheme?16:10, ShadowDepth=1, Opacity=IsDarkTheme?.28:.06 } };
    }
    private static TextBlock Text(string text, double size=13, string color="#263249", bool bold=false)
    {
        var normalized = size >= 20 ? 20 : size >= 15 ? 15 : size <= 11 ? 11 : 13;
        return new TextBlock { Text=Localization.Translate(text), Tag=text, FontSize=normalized, Foreground=PaletteBrush(color), FontWeight=bold?FontWeights.SemiBold:FontWeights.Normal, TextWrapping=TextWrapping.Wrap, FlowDirection=Localization.Direction };
    }
    private static StackPanel Stack(params UIElement[] children)
    {
        var p = new StackPanel(); foreach (var child in children) p.Children.Add(child); return p;
    }
    private static Button Button(string caption, RoutedEventHandler handler, bool primary=false)
    {
        var b = new Button { Content=Localization.Translate(caption), Style=(Style)Instance!.FindResource(primary?"PrimaryButton":"SecondaryButton"), Margin=new Thickness(0,12,8,0), HorizontalAlignment=HorizontalAlignment.Left };
        Instance!._originalText[b] = caption;
        b.Click += handler; return b;
    }
    private static DataGrid GridTable<T>(IEnumerable<T> items, params (string Header,string Path,double Width)[] columns)
    {
        var grid = new DataGrid { ItemsSource=items, AutoGenerateColumns=false, IsReadOnly=true, CanUserSortColumns=true, Margin=new Thickness(0,12,0,0) };
        foreach(var col in columns) grid.Columns.Add(new DataGridTextColumn { Header=Localization.Translate(col.Header), Binding=new System.Windows.Data.Binding(col.Path), Width=col.Width<0?new DataGridLength(1,DataGridLengthUnitType.Star):new DataGridLength(col.Width) });
        return grid;
    }

    private void Navigate_Click(object sender, RoutedEventArgs e)
    {
        if (sender is Button b && b.Tag is string page) Navigate(page);
    }
    private void Navigate(string page)
    {
        _page=page;
        var i=Array.IndexOf(PageNames,page);
        PageTitle.Text=Localization.Translate(page); PageSubtitle.Text=Localization.Translate(Subtitles[Math.Max(0,i)]);
        foreach (var nav in FindVisualChildren<Button>(this).Where(x => x.Tag is string))
        {
            var active = string.Equals((string)nav.Tag, page, StringComparison.Ordinal);
            nav.Background = active ? (Brush)FindResource("SelectedFill") : Brushes.Transparent;
            nav.Foreground = active ? (Brush)FindResource("AccentBrush") : (Brush)FindResource("SecondaryText");
        }
        PageHost.Children.Clear();
        switch(page)
        {
            case "Visão geral": BuildDashboard(); break;
            case "Arquivos": BuildFiles(); break;
            case "Pastas": BuildFolders(); break;
            case "Mapa": BuildMap(); break;
            case "Duplicados": BuildDuplicates(); break;
            case "Insights": BuildInsights(); break;
            case "Histórico": BuildHistory(); break;
            case "Favoritos": BuildFavorites(); break;
            case "Ajustes": BuildSettings(); break;
        }
    }

    private void BuildDashboard()
    {
        if (_scan is null) { PageHost.Children.Add(Card(Stack(Text("Seu armazenamento, sem caixa-preta.",23,"#172033",true),Text("Escolha uma pasta para começar. O Atlas vai organizar o espaço ocupado, destacar arquivos grandes e mostrar como tudo se distribui.",14,"#7B879B"),Button("＋  Analisar uma pasta",Scan_Click,true)))); return; }
        var cards = new UniformGrid { Columns=4, Margin=new Thickness(0,0,0,16) };
        cards.Children.Add(Metric("Espaço analisado",Size(_scan.TotalBytes),"Volume total encontrado","#0A84FF"));
        cards.Children.Add(Metric("Arquivos",_scan.Files.Count.ToString("N0"),"Itens identificados","#30D158"));
        cards.Children.Add(Metric("Pastas",_scan.FolderCount.ToString("N0"),"Diretórios percorridos","#FF9F0A"));
        cards.Children.Add(Metric("Unidade livre",Size(_scan.DiskFree),"Espaço disponível no disco","#BF5AF2"));
        PageHost.Children.Add(cards);
        var split = new Grid(); split.ColumnDefinitions.Add(new ColumnDefinition()); split.ColumnDefinitions.Add(new ColumnDefinition { Width=new GridLength(16) }); split.ColumnDefinitions.Add(new ColumnDefinition { Width=new GridLength(0.9,GridUnitType.Star) });
        var extPanel=Stack(Text("Distribuição por tipo",16,"#172033",true),Text("Espaço ocupado pelas extensões mais comuns.",11,"#8792A5"));
        var ext = _scan.Files.GroupBy(x=>string.IsNullOrWhiteSpace(x.Extension)?"Sem extensão":x.Extension).Select(g=>new {Name=g.Key,Bytes=g.Sum(x=>x.Size)}).OrderByDescending(x=>x.Bytes).Take(8).ToList();
        foreach(var item in ext)
        {
            var line=new Grid { Margin=new Thickness(0,10,0,0) }; line.ColumnDefinitions.Add(new ColumnDefinition()); line.ColumnDefinitions.Add(new ColumnDefinition { Width= new GridLength(100) });
            line.Children.Add(Text(item.Name,12,"#344158",true));
            var right=Text(Size(item.Bytes),11,"#7B879B"); right.HorizontalAlignment=HorizontalAlignment.Right; Grid.SetColumn(right,1); line.Children.Add(right);
            extPanel.Children.Add(line);
            var bar=Bar(item.Bytes/(double)Math.Max(1,_scan.TotalBytes));
            extPanel.Children.Add(bar);
        }
        var largest=Stack(Text("Maiores arquivos",16,"#172033",true),Text("Os itens que mais ocupam espaço.",11,"#8792A5"));
        foreach(var f in _scan.Files.Take(7)) largest.Children.Add(new Border { Padding=new Thickness(0,9,0,9), BorderBrush=PaletteBrush(IsDarkTheme?"#3A3A3C":"#E8E8EB"), BorderThickness=new Thickness(0,0,0,1), Child=Stack(Text(f.Name,12,"#344158",true),Text(Localization.Format("{0}  ·  {1}",Size(f.Size),f.Folder),10,"#8792A5")) });
        var a=Card(extPanel); var c=Card(largest); Grid.SetColumn(c,2); split.Children.Add(a); split.Children.Add(c);
        PageHost.Children.Add(split);
        PageHost.Children.Add(Card(Stack(Text("Análise concluída",15,"#172033",true),Text(Localization.Format("{0} arquivos examinados em {1} segundos. {2} itens ignorados ou com avisos.",_scan.Files.Count.ToString("N0"),_scan.DurationSeconds.ToString("0.0"),_scan.SkippedCount.ToString("N0")),12,"#7B879B"))));
    }

    private Border Metric(string label,string value,string note,string color)
    {
        var stack=Stack(Text(label,11,"#8290A5",true),Text(value,20,"#172033",true),Text(note,11,"#8792A5"));
        var bar=new Border { Width=24,Height=3,Background=new SolidColorBrush(ParseColor(color)),CornerRadius=new CornerRadius(2),Margin=new Thickness(0,0,0,10) };
        stack.Children.Insert(0,bar);
        return withMargin(Card(stack,new Thickness(17)),new Thickness(0,0,10,0));
    }
    private static Border withMargin(Border border,Thickness margin){border.Margin=margin;return border;}
    private static Border Bar(double f)
    {
        f=Math.Clamp(f,0,1);
        var g=new Grid();
        g.ColumnDefinitions.Add(new ColumnDefinition { Width=new GridLength(Math.Max(f,0.0001),GridUnitType.Star) });
        g.ColumnDefinitions.Add(new ColumnDefinition { Width=new GridLength(Math.Max(1-f,0.0001),GridUnitType.Star) });
        g.Children.Add(new Border { Background=PaletteBrush("#0088FF"), CornerRadius=new CornerRadius(2) });
        return new Border { Height=4, CornerRadius=new CornerRadius(2), ClipToBounds=true, Margin=new Thickness(0,6,0,0), Background=PaletteBrush(IsDarkTheme?"#3A3A3C":"#E8E8EB"), Child=g };
    }

    private void BuildFiles()
    {
        if (_scan is null) { PageHost.Children.Add(Empty("Analise uma pasta para explorar os arquivos.")); return; }
        var search=new TextBox { Margin=new Thickness(0,12,0,12) };
        search.ToolTip=Localization.Translate("Pesquisar por nome, extensão ou caminho");
        var rows=new ObservableCollection<FileRow>(_scan.Files);
        var table=GridTable(rows,("Nome","Name",240),("Tamanho","SizeLabel",110),("Tipo","Extension",100),("Modificado","Modified",170),("Local","Folder",-1));
        search.TextChanged += (_,_) => { var q=search.Text.Trim(); table.ItemsSource=string.IsNullOrEmpty(q)?_scan.Files:_scan.Files.Where(x=>x.Name.Contains(q,StringComparison.OrdinalIgnoreCase)||x.Path.Contains(q,StringComparison.OrdinalIgnoreCase)||x.Extension.Contains(q,StringComparison.OrdinalIgnoreCase)); };
        PageHost.Children.Add(Card(Stack(Text(Localization.Format("{0} arquivos encontrados",_scan.Files.Count.ToString("N0")),14,"#172033",true),search,table)));
    }

    private void BuildFolders()
    {
        if (_scan is null) { PageHost.Children.Add(Empty("Analise uma pasta para visualizar a hierarquia.")); return; }
        var rows=_scan.Files.GroupBy(x=>x.Folder).Select(g=>new FolderRow { Folder=g.Key, Files=g.Count(), Bytes=g.Sum(x=>x.Size) }).OrderByDescending(x=>x.Bytes).ToList();
        PageHost.Children.Add(Card(Stack(Text("Pastas por espaço ocupado",16,"#172033",true),Text("Tamanho agregado dos arquivos encontrados em cada diretório.",11,"#8792A5"),GridTable(rows,("Pasta","Folder",-1),("Arquivos","Files",100),("Tamanho","SizeText",130)))));
    }
    private sealed class FolderRow { public string Folder {get;set;}=""; public int Files {get;set;} public long Bytes {get;set;} public string SizeText=>Size(Bytes); }

    private void BuildMap()
    {
        if (_scan is null) { PageHost.Children.Add(Empty("O mapa aparece depois da primeira análise.")); return; }
        var panel=Stack(Text("Mapa de armazenamento",17,"#172033",true),Text("Cada bloco representa a proporção ocupada por um arquivo.",11,"#8792A5"));
        var wrap=new WrapPanel { Margin=new Thickness(0,18,0,0) };
        var top=_scan.Files.Take(45).ToList();
        var max=Math.Max(1,top.FirstOrDefault()?.Size??1);
        foreach(var f in top)
        {
            var width=100+Math.Min(190,Math.Sqrt((double)f.Size/max)*190);
            var hue=ParseColor(TilePalette[Math.Abs((f.Extension??"").ToLowerInvariant().GetHashCode())%TilePalette.Length]);
            var tile=new Border { Width=width,Height=85,Margin=new Thickness(3),CornerRadius=new CornerRadius(10),Padding=new Thickness(10),ClipToBounds=true,Background=new SolidColorBrush(Color.FromArgb(0x2E,hue.R,hue.G,hue.B)),BorderBrush=new SolidColorBrush(Color.FromArgb(0x66,hue.R,hue.G,hue.B)),BorderThickness=new Thickness(1),Child=Stack(Text(f.Name,11,"#1D1D1F",true),Text(Size(f.Size),10,"#86868B")) };
            wrap.Children.Add(tile);
        }
        panel.Children.Add(wrap); PageHost.Children.Add(Card(panel));
    }

    private void BuildDuplicates()
    {
        if (_scan is null) { PageHost.Children.Add(Empty("Analise uma pasta antes de procurar duplicados.")); return; }
        var panel=Stack(Text("Cópias com conteúdo idêntico",16,"#172033",true),Text("A comparação usa SHA-256. O Atlas não apaga arquivos.",11,"#8792A5"));
        panel.Children.Add(Button("Verificar duplicados",Duplicates_Click,true));
        if (_duplicateGroups.Count>0)
        {
            var rows=_duplicateGroups.SelectMany(g=>g).Select(f=>new DuplicateRow { Name=f.Name,SizeText=Size(f.Size),Folder=f.Folder }).ToList();
            panel.Children.Add(GridTable(rows,("Nome","Name",220),("Tamanho","SizeText",110),("Local","Folder",-1)));
        }
        else panel.Children.Add(Text("A verificação ainda não foi executada.",12,"#7B879B"));
        PageHost.Children.Add(Card(panel));
    }
    private sealed class DuplicateRow { public string Name{get;set;}="";public string SizeText{get;set;}="";public string Folder{get;set;}=""; }

    private void BuildInsights()
    {
        if (_scan is null) { PageHost.Children.Add(Empty("Os insights aparecem após uma análise.")); return; }
        var old=_scan.Files.Where(f=>DateTime.TryParse(f.Modified,out var d)&&d<DateTime.Now.AddDays(-365)).ToList();
        var big=_scan.Files.Where(f=>f.Size>=1024L*1024*1024).ToList();
        var p=Stack(Text("O que merece atenção",17,"#172033",true),Text(Localization.Format("{0} arquivos com mais de 1 GB · {1} arquivos sem alteração há mais de um ano · {2} pastas vazias · {3} avisos.",big.Count,old.Count,_scan.EmptyFolders.Count,_scan.Errors.Count),12,"#7B879B"));
        p.Children.Add(GridTable(big.Select(f=>new {f.Name,Size=Size(f.Size),f.Modified,f.Folder}),("Nome","Name",180),("Tamanho","Size",100),("Modificado","Modified",170),("Local","Folder",-1)));
        PageHost.Children.Add(Card(p));
    }

    private void BuildHistory()
    {
        var path=Path.Combine(_dataDir,"history.json");
        var rows=new List<HistoryRow>();
        try { if(File.Exists(path)) rows=JsonSerializer.Deserialize<List<HistoryRow>>(File.ReadAllText(path))??[]; } catch {}
        _history.Clear(); foreach(var r in rows) _history.Add(r);
        if(rows.Count==0){PageHost.Children.Add(Empty("Seu histórico começa na próxima análise."));return;}
        var panel=Stack(Text("Análises recentes",16,"#172033",true),Text("Registros locais deste computador.",11,"#8792A5"));
        panel.Children.Add(GridTable(_history,("Pasta","Root",300),("Data","ScannedAt",170),("Arquivos","FileCount",90),("Espaço","TotalBytesLabel",-1)));
        PageHost.Children.Add(Card(panel));
    }
    private void BuildFavorites()
    {
        var panel=Stack(Text("Pastas favoritas",16,"#172033",true),Text("Acesso rápido aos locais que você usa com frequência.",11,"#8792A5"));
        if(_favorites.Count==0) panel.Children.Add(Text("Nenhuma pasta favorita ainda. Depois de analisar uma pasta, adicione-a aqui.",12,"#7B879B"));
        foreach(var fav in _favorites)
        {
            var row=new DockPanel { Margin=new Thickness(0,10,0,0) };
            var run=Button("Analisar",async (_,_)=>await StartScan(fav)); run.Margin=new Thickness(12,0,0,0); DockPanel.SetDock(run,Dock.Right); row.Children.Add(run);
            row.Children.Add(Text(fav,12,"#344158"));
            panel.Children.Add(row);
        }
        if(_scan is not null) panel.Children.Add(Button("＋  Adicionar pasta atual",(_,_)=>{if(!_favorites.Contains(_scan.Root)){_favorites.Add(_scan.Root);SaveLocalState();Navigate("Favoritos");}}));
        PageHost.Children.Add(Card(panel));
    }
    private void BuildSettings()
    {
        var panel=Stack(Text("Preferências",17,"#172033",true),Text("As escolhas ficam salvas localmente.",11,"#8792A5"));
        panel.Children.Add(Text("Idioma",15,"#344158",true));
        var languageOptions = Localization.Languages.Select(x => x.Code == "auto" ? x with { Name = Localization.Translate("Automático (idioma do Windows)") } : x).ToArray();
        var languagePicker = new ComboBox { ItemsSource=languageOptions, DisplayMemberPath="Name", SelectedValuePath="Code", SelectedValue=_language, MinWidth=250, Height=30, Margin=new Thickness(0,8,0,18), FlowDirection=Localization.Direction };
        languagePicker.SelectionChanged += (_,_) => { if(languagePicker.SelectedValue is string code && code != _language) { _language=code; Localization.Configure(_language); SaveLocalState(); ApplyLanguage(); Navigate("Ajustes"); } };
        panel.Children.Add(languagePicker);
        panel.Children.Add(Text("Aparência",15,"#344158",true));
        var theme = new ToggleButton { Style=(Style)FindResource("MacSwitch"), IsChecked=_dark };
        theme.Checked += (_,_) => { _dark=true; SaveLocalState(); ApplyTheme(); Navigate("Ajustes"); };
        theme.Unchecked += (_,_) => { _dark=false; SaveLocalState(); ApplyTheme(); Navigate("Ajustes"); };
        var themeRow=new DockPanel { Margin=new Thickness(0,12,0,20) }; DockPanel.SetDock(theme,Dock.Right); themeRow.Children.Add(theme); themeRow.Children.Add(new TextBlock { Text=Localization.Translate("Usar aparência escura"), Tag="Usar aparência escura", FontSize=13, VerticalAlignment=VerticalAlignment.Center, Foreground=(Brush)FindResource("PrimaryText"), FlowDirection=Localization.Direction }); panel.Children.Add(themeRow);
        panel.Children.Add(Text("Motor de análise",15,"#344158",true));
        panel.Children.Add(Text("O Atlas usa o scanner Python existente por uma ponte local. Os dados não são enviados para a internet.",13,"#7B879B"));
        PageHost.Children.Add(Card(panel));
    }
    private void CaptureOriginalText()
    {
        foreach (var item in FindVisualChildren<TextBlock>(this))
        {
            item.Tag = item.Text;
            _originalText[item] = item.Text;
        }
        foreach (var item in FindVisualChildren<Button>(this))
            if (item.Content is string caption) _originalText[item] = caption;
        foreach (var item in FindVisualChildren<FrameworkElement>(this))
            if (item.ToolTip is string tip) _originalText[item] = tip;
    }

    private void ApplyLanguage()
    {
        Localization.Configure(_language);
        FlowDirection = Localization.Direction;
        foreach (var item in FindVisualChildren<TextBlock>(this))
        {
            if ((ReferenceEquals(item, CurrentPath) && _scan is not null) || ReferenceEquals(item, StatusText)) continue;
            var source = item.Tag as string ?? (_originalText.TryGetValue(item, out var saved) ? saved : item.Text);
            item.Text = Localization.Translate(source);
            item.FlowDirection = Localization.Direction;
        }
        foreach (var item in FindVisualChildren<Button>(this))
            if (_originalText.TryGetValue(item, out var caption) && item.Content is string) item.Content = Localization.Translate(caption);
        foreach (var item in FindVisualChildren<FrameworkElement>(this))
            if (_originalText.TryGetValue(item, out var tip) && item.ToolTip is string) item.ToolTip = Localization.Translate(tip);
        StatusText.Text = Localization.Translate(_statusMessage);
        Navigate(_page);
    }
    private Border Empty(string message)=>Card(Stack(Text(message,16,"#172033",true),Text("Escolha uma pasta para preencher esta área com dados reais.",12,"#7B879B"),Button("Analisar pasta",Scan_Click,true)));

    private async void Scan_Click(object sender,RoutedEventArgs e)
    {
        var dialog=new OpenFolderDialog { Title=Localization.Translate("Escolha uma pasta para analisar"), Multiselect=false };
        if(dialog.ShowDialog(this)==true) await StartScan(dialog.FolderName);
    }
    private async Task StartScan(string folder)
    {
        try
        {
            SetBusy(true,"Analisando arquivos…");
            using var response=await _bridge.CallAsync(new { command="scan", root=folder });
            _scan=JsonSerializer.Deserialize<ScanData>(response.RootElement.GetProperty("scan").GetRawText())??throw new InvalidOperationException("Resposta de análise vazia.");
            CurrentPath.Text=_scan.Root; _duplicateGroups.Clear();
            Navigate(_page); SetStatus(Localization.Format("{0} arquivos analisados em {1}s",_scan.Files.Count.ToString("N0"),_scan.DurationSeconds.ToString("0.0")));
        }
        catch(Exception ex){MessageBox.Show(this,Localization.Translate(ex.Message),"Atlas",MessageBoxButton.OK,MessageBoxImage.Error);SetStatus("A análise não pôde ser concluída.");}
        finally{SetBusy(false);}
    }
    private async void Duplicates_Click(object sender,RoutedEventArgs e)
    {
        if(_scan is null)return;
        try
        {
            SetBusy(true,"Comparando conteúdo…");
            using var response=await _bridge.CallAsync(new {command="duplicates",files=_scan.Files});
            _duplicateGroups=JsonSerializer.Deserialize<List<List<FileRow>>>(response.RootElement.GetProperty("groups").GetRawText())??[];
            Navigate("Duplicados");SetStatus(Localization.Format("{0} grupos de duplicados encontrados.",_duplicateGroups.Count));
        }
        catch(Exception ex){MessageBox.Show(this,Localization.Translate(ex.Message),"Atlas",MessageBoxButton.OK,MessageBoxImage.Error);}
        finally{SetBusy(false);}
    }
    private async void Export_Click(object sender,RoutedEventArgs e)
    {
        if(_scan is null){MessageBox.Show(this,Localization.Translate("Faça uma análise antes de exportar."),"Atlas",MessageBoxButton.OK,MessageBoxImage.Information);return;}
        var dialog=new SaveFileDialog { Title=Localization.Translate("Exportar relatório"), FileName="atlas-relatorio", Filter=Localization.Translate("Planilha CSV (*.csv)|*.csv|Relatório HTML (*.html)|*.html|Relatório PDF (*.pdf)|*.pdf"), FilterIndex=1, AddExtension=true };
        if(dialog.ShowDialog(this)!=true)return;
        var format=dialog.FilterIndex switch { 1=>"csv",2=>"html",3=>"pdf",_=>"csv" };
        try
        {
            SetBusy(true,"Preparando relatório…");
            var scanJson=JsonSerializer.SerializeToElement(_scan,new JsonSerializerOptions { PropertyNamingPolicy=JsonNamingPolicy.SnakeCaseLower });
            using var response=await _bridge.CallAsync(new { command="export", scan=scanJson, format, destination=dialog.FileName, language=Localization.EffectiveCode });
            SetStatus("Relatório exportado com sucesso.");
            MessageBox.Show(this,Localization.Translate("O relatório foi salvo em:")+"\n"+dialog.FileName,"Atlas",MessageBoxButton.OK,MessageBoxImage.Information);
        }
        catch(Exception ex){MessageBox.Show(this,Localization.Translate(ex.Message),Localization.Translate("Falha na exportação"),MessageBoxButton.OK,MessageBoxImage.Error);}
        finally{SetBusy(false);}
    }

    private void SetBusy(bool busy,string message=""){ BusyBar.Visibility=busy?Visibility.Visible:Visibility.Collapsed;if(!string.IsNullOrWhiteSpace(message)){_statusMessage=message;StatusText.Text=Localization.Translate(message);}BodyGrid.IsEnabled=!busy;}
    private void SetStatus(string message){_statusMessage=message;StatusText.Text=Localization.Translate(message);}

    private void ApplyTheme()
    {
        IsDarkTheme = _dark;
        void Set(string key,string hex) => Resources[key] = new SolidColorBrush(ParseColor(hex));
        if (_dark)
        {
            Set("WindowBackground","#1E1E1E"); Set("ContentBackground","#1E1E1E");
            Set("GlassSurface","#2C2C2E"); Set("SidebarSurface","#262628");
            Set("PrimaryText","#F5F5F7"); Set("SecondaryText","#98989D");
            Set("Separator","#1FFFFFFF"); Set("ControlFill","#3A3A3C");
            Set("AccentBrush","#0091FF"); Set("HoverFill","#14FFFFFF");
            Set("SelectedFill","#330091FF"); Set("CardSurface","#272729");
            Set("SubtleSurface","#29292C"); Set("GridLine","#14FFFFFF");
        }
        else
        {
            Set("WindowBackground","#FFFFFF"); Set("ContentBackground","#FFFFFF");
            Set("GlassSurface","#F6F6F8"); Set("SidebarSurface","#F0F0F3");
            Set("PrimaryText","#1D1D1F"); Set("SecondaryText","#86868B");
            Set("Separator","#14000000"); Set("ControlFill","#E8E8EB");
            Set("AccentBrush","#0088FF"); Set("HoverFill","#0F000000");
            Set("SelectedFill","#1F0088FF"); Set("CardSurface","#FFFFFF");
            Set("SubtleSurface","#F7F7F9"); Set("GridLine","#14000000");
        }
        Background=(Brush)Resources["WindowBackground"];
        RootSurface.Background=(Brush)Resources["WindowBackground"];
        ApplyDwmTheme();
    }
    private static IEnumerable<T> FindVisualChildren<T>(DependencyObject root) where T : DependencyObject
    {
        for (int i=0;i<VisualTreeHelper.GetChildrenCount(root);i++)
        {
            var child=VisualTreeHelper.GetChild(root,i);
            if (child is T t) yield return t;
            foreach(var nested in FindVisualChildren<T>(child)) yield return nested;
        }
    }
    private void CloseWindow_Click(object sender,RoutedEventArgs e) => Close();
    private void MinimizeWindow_Click(object sender,RoutedEventArgs e) => WindowState=WindowState.Minimized;
    private void MaximizeWindow_Click(object sender,RoutedEventArgs e) => WindowState=WindowState==WindowState.Maximized?WindowState.Normal:WindowState.Maximized;
    private void ApplyDwmTheme()
    {
        var handle=new WindowInteropHelper(this).Handle;
        if(handle==IntPtr.Zero)return;
        try
        {
            int dark=_dark?1:0;
            DwmSetWindowAttribute(handle,20,ref dark,sizeof(int));
            int corners=2;
            DwmSetWindowAttribute(handle,33,ref corners,sizeof(int));
            int border=_dark?0x003C3A3A:0x00D8D4D4;
            DwmSetWindowAttribute(handle,34,ref border,sizeof(int));
        }
        catch { }
    }
    [DllImport("dwmapi.dll")]
    private static extern int DwmSetWindowAttribute(IntPtr hwnd,int attribute,ref int value,int size);
    protected override void OnSourceInitialized(EventArgs e)
    {
        base.OnSourceInitialized(e);
        ApplyDwmTheme();
    }
}
