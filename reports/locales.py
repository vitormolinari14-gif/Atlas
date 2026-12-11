from __future__ import annotations

# Offline report translations. Order: en, es, fr, de, it, ru, zh-CN, ja, ko, ar, he.
_CODES = ("en", "es", "fr", "de", "it", "ru", "zh-CN", "ja", "ko", "ar", "he")

_TEXT = {
    "report_title": ["Atlas · Storage report","Atlas · Informe de almacenamiento","Atlas · Rapport de stockage","Atlas · Speicherbericht","Atlas · Rapporto di archiviazione","Atlas · Отчёт о хранилище","Atlas · 存储报告","Atlas · ストレージレポート","Atlas · 저장소 보고서","Atlas · تقرير التخزين","Atlas · דוח אחסון"],
    "storage_report": ["Storage report","Informe de almacenamiento","Rapport de stockage","Speicherbericht","Rapporto di archiviazione","Отчёт о хранилище","存储报告","ストレージレポート","저장소 보고서","تقرير التخزين","דוח אחסון"],
    "analyzed_space": ["Storage analyzed","Espacio analizado","Espace analysé","Analysierter Speicher","Spazio analizzato","Проанализировано","已分析空间","分析済み容量","분석된 저장 공간","المساحة التي تم تحليلها","שטח שנותח"],
    "files": ["Files","Archivos","Fichiers","Dateien","File","Файлы","文件","ファイル","파일","الملفات","קבצים"],
    "folders": ["Folders","Carpetas","Dossiers","Ordner","Cartelle","Папки","文件夹","フォルダー","폴더","المجلدات","תיקיות"],
    "by_type": ["Distribution by type","Distribución por tipo","Répartition par type","Verteilung nach Typ","Distribuzione per tipo","Распределение по типам","按类型分布","種類別の分布","유형별 분포","التوزيع حسب النوع","התפלגות לפי סוג"],
    "analyzed_files": ["Scanned files","Archivos analizados","Fichiers analysés","Gescannte Dateien","File analizzati","Просканированные файлы","已分析文件","分析済みファイル","분석된 파일","الملفات التي تم فحصها","קבצים שנסרקו"],
    "up_to_5000": ["Showing up to 5,000 records.","Mostrando hasta 5.000 registros.","Affichage de 5 000 enregistrements maximum.","Es werden bis zu 5.000 Einträge angezeigt.","Visualizzazione di un massimo di 5.000 record.","Показано до 5 000 записей.","最多显示 5,000 条记录。","最大 5,000 件を表示します。","최대 5,000개 항목을 표시합니다.","يتم عرض ما يصل إلى 5000 سجل.","מוצגות עד 5,000 רשומות."],
    "name": ["Name","Nombre","Nom","Name","Nome","Имя","名称","名前","이름","الاسم","שם"],
    "path": ["Path","Ruta","Chemin","Pfad","Percorso","Путь","路径","パス","경로","المسار","נתיב"],
    "folder": ["Folder","Carpeta","Dossier","Ordner","Cartella","Папка","文件夹","フォルダー","폴더","مجلد","תיקייה"],
    "extension": ["Extension","Extensión","Extension","Erweiterung","Estensione","Расширение","扩展名","拡張子","확장자","الامتداد","סיומת"],
    "size_bytes": ["Size (bytes)","Tamaño (bytes)","Taille (octets)","Größe (Bytes)","Dimensione (byte)","Размер (байты)","大小（字节）","サイズ（バイト）","크기(바이트)","الحجم (بايت)","גודל (בתים)"],
    "size": ["Size","Tamaño","Taille","Größe","Dimensione","Размер","大小","サイズ","크기","الحجم","גודל"],
    "modified": ["Modified","Modificado","Modifié","Geändert","Modificato","Изменён","修改时间","更新日時","수정됨","تاريخ التعديل","שונה"],
    "location": ["Location","Ubicación","Emplacement","Ort","Posizione","Расположение","位置","場所","위치","الموقع","מיקום"],
    "type": ["Type","Tipo","Type","Typ","Tipo","Тип","类型","種類","유형","النوع","סוג"],
    "generated_local": ["Generated locally by Atlas. No files were changed.","Generado localmente por Atlas. No se modificó ningún archivo.","Généré localement par Atlas. Aucun fichier n’a été modifié.","Lokal von Atlas erstellt. Es wurden keine Dateien geändert.","Generato localmente da Atlas. Nessun file è stato modificato.","Создано локально Atlas. Файлы не изменялись.","由 Atlas 在本地生成。未修改任何文件。","Atlas によってローカルで生成されました。ファイルは変更されていません。","Atlas에서 로컬로 생성했습니다. 파일은 변경되지 않았습니다.","تم إنشاؤه محليًا بواسطة Atlas. لم يتم تغيير أي ملفات.","נוצר מקומית על ידי Atlas. לא שונו קבצים."],
    "file": ["File","Archivo","Fichier","Datei","File","Файл","文件","ファイル","파일","ملف","קובץ"],
    "generated_at": ["Generated at:","Generado el:","Généré le :","Erstellt am:","Generato il:","Создано:","生成时间：","生成日時:","생성 시간:","تاريخ الإنشاء:","נוצר בתאריך:"],
    "folder_label": ["Folder:","Carpeta:","Dossier :","Ordner:","Cartella:","Папка:","文件夹：","フォルダー:","폴더:","المجلد:","תיקייה:"],
    "reportlab_required": ["Install the reportlab dependency to export PDF.","Instala la dependencia reportlab para exportar PDF.","Installez la dépendance reportlab pour exporter en PDF.","Installieren Sie die Abhängigkeit reportlab, um PDF zu exportieren.","Installa la dipendenza reportlab per esportare in PDF.","Установите reportlab для экспорта в PDF.","安装 reportlab 依赖项以导出 PDF。","PDF をエクスポートするには reportlab をインストールしてください。","PDF를 내보내려면 reportlab 종속성을 설치하세요.","ثبّت مكتبة reportlab لتصدير PDF.","התקן את התלות reportlab כדי לייצא PDF."],
}

def translate(key: str, language: str = "pt-BR") -> str:
    if language == "pt-BR":
        return {
            "report_title": "Atlas · Relatório",
            "storage_report": "Relatório de armazenamento",
            "analyzed_space": "Espaço analisado",
            "files": "Arquivos",
            "folders": "Pastas",
            "by_type": "Distribuição por tipo",
            "analyzed_files": "Arquivos analisados",
            "up_to_5000": "Exibindo até 5.000 registros.",
            "name": "Nome", "path": "Caminho", "folder": "Pasta",
            "extension": "Extensão", "size_bytes": "Tamanho (bytes)",
            "size": "Tamanho", "modified": "Modificado", "location": "Local",
            "type": "Tipo", "generated_local": "Gerado localmente pelo Atlas. Nenhum arquivo foi alterado.",
            "file": "Arquivo", "generated_at": "Gerado em:", "folder_label": "Pasta:",
            "reportlab_required": "Para exportar PDF, instale a dependência reportlab.",
        }.get(key, key)
    try:
        return _TEXT[key][_CODES.index(language)]
    except (KeyError, ValueError):
        return _TEXT.get(key, [key] * len(_CODES))[0]
