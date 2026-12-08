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

// ---------- قصص الأنبياء (Ibn Kathir, Qisas al-Anbiya) ----------

public class ProphetIndexItem
{
    public string Id { get; set; } = "";
    public string Name { get; set; } = "";
    public int Order { get; set; }
    public int Sections { get; set; }
    public int Chars { get; set; }
    public int Quotes { get; set; }
    public int LinkedQuotes { get; set; }
    public bool Assembled { get; set; }
}

public class ProphetSegment
{
    public string T { get; set; } = "";
    public bool Q { get; set; }
    public int? S { get; set; }
    public int? A { get; set; }
    public string? Sn { get; set; }
}

public class ProphetSection
{
    public string Book { get; set; } = "";
    public string Volume { get; set; } = "";
    public string VolumeName { get; set; } = "";
    public string Heading { get; set; } = "";
    public string Url { get; set; } = "";
    public List<List<ProphetSegment>> Paras { get; set; } = new();
}

public class ProphetDoc
{
    public string Id { get; set; } = "";
    public string Name { get; set; } = "";
    public int Order { get; set; }
    public List<ProphetSection> Sections { get; set; } = new();
    public int Chars { get; set; }
    public int Quotes { get; set; }
    public int LinkedQuotes { get; set; }
    public bool Assembled { get; set; }
}

public class ProphetUnrouted
{
    public string Volume { get; set; } = "";
    public string Heading { get; set; } = "";
    public int Paras { get; set; }
}

// Tasbih counter (data/tasbih.json, built from the adhkar data).
public class TasbihDoc
{
    public TasbihSource? Sources { get; set; }
    public List<TasbihItem>? Items { get; set; }
}

public class TasbihSource
{
    public string? Book { get; set; }
    public string? Note { get; set; }
}

public class TasbihItem
{
    public string Phrase { get; set; } = "";
    public int? Count { get; set; }
    public string Source { get; set; } = "";
    public string Chapter { get; set; } = "";
    public string Section { get; set; } = "";
}

public class TasbihState
{
    public int Index { get; set; }
    public int Total { get; set; }
    public Dictionary<string, int>? Counts { get; set; }
}
