namespace SadaqahJariyah.Models;

public class SurahIndexItem
{
    public int Number { get; set; }
    public string Name { get; set; } = "";
    public string EnglishName { get; set; } = "";
    public string Type { get; set; } = "";
    public int Count { get; set; }
}

public class Ayah
{
    public int I { get; set; }
    public string T { get; set; } = "";
    public string F { get; set; } = "";
}

public class Surah
{
    public int Number { get; set; }
    public string Name { get; set; } = "";
    public string EnglishName { get; set; } = "";
    public string Type { get; set; } = "";
    public int Count { get; set; }
    public List<Ayah> Ayahs { get; set; } = new();
}

public class Grade
{
    public string Scholar { get; set; } = "";
    public string GradeName { get; set; } = "";

    // the JSON key is "grade"; map it explicitly
    [System.Text.Json.Serialization.JsonPropertyName("grade")]
    public string GradeValue { get; set; } = "";
}

public class Sharh
{
    public string Text { get; set; } = "";
    public string Source { get; set; } = "";
}

public class HadithItem
{
    public string Id { get; set; } = "";
    public string Book { get; set; } = "";
    public string BookAr { get; set; } = "";
    public int Number { get; set; }
    public string Topic { get; set; } = "";
    public string Text { get; set; } = "";
    public List<Grade> Grades { get; set; } = new();
    public string? GradeNote { get; set; }
    public Sharh? Sharh { get; set; }
    public string Url { get; set; } = "";
}

public class HadithDoc
{
    public List<string> Topics { get; set; } = new();
    public List<HadithItem> Items { get; set; } = new();
}

public class SeerahSection
{
    public string Era { get; set; } = "";
    public string Title { get; set; } = "";
    public string Text { get; set; } = "";
    public int Chars { get; set; }
    public string Url { get; set; } = "";
}

public class SeerahEra
{
    public string Name { get; set; } = "";
    public List<SeerahSection> Sections { get; set; } = new();
}

public class SourceRef
{
    public string Title { get; set; } = "";
    public string Provider { get; set; } = "";
    public string? Author { get; set; }
    public string? Url { get; set; }
    public string? Note { get; set; }
    public string? License { get; set; }
}

public class SeerahDoc
{
    public string Title { get; set; } = "";
    public string Book { get; set; } = "";
    public string Author { get; set; } = "";
    public SourceRef Source { get; set; } = new();
    public List<SeerahEra> Eras { get; set; } = new();
}

public class DhikrItem
{
    public string Cat { get; set; } = "";
    public List<string> Texts { get; set; } = new();
    public List<string> Ref { get; set; } = new();
}

public class AdhkarSection
{
    public string Name { get; set; } = "";
    public List<DhikrItem> Items { get; set; } = new();
}

public class QuranDua
{
    public int S { get; set; }
    public int A { get; set; }
    public string Text { get; set; } = "";
    public string Surah { get; set; } = "";
}

public class AdhkarDoc
{
    public List<AdhkarSection> Sections { get; set; } = new();
    public List<QuranDua> QuranDuas { get; set; } = new();
}

public class SearchEntry
{
    public string K { get; set; } = "";
    public int S { get; set; }
    public int A { get; set; }
    public string X { get; set; } = "";
}

public class SourceDoc
{
    public SourceRef? Quran { get; set; }
    public SourceRef? Tafsir { get; set; }
    public Dictionary<string, object>? Stats { get; set; }
}
