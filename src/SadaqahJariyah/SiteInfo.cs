namespace SadaqahJariyah;

/// <summary>
/// Everything about the person this site is dedicated to lives here.
/// To put the name on the site, fill in <see cref="Dedication"/> (and, if you
/// like, <see cref="DedicationNote"/>). Nothing else needs to change.
/// </summary>
public static class SiteInfo
{
    // ▼▼▼ اكتب الاسم هنا ▼▼▼
    public const string Dedication = "";
    // ▲▲▲ اكتب الاسم هنا ▲▲▲

    public const string DedicationNote = "";
    public const string SiteTitle = "صدقة جارية";
    public const string Tagline = "علمٌ يُنتفع به، وصدقةٌ تبقى بعد العبد";

    public static bool HasName => !string.IsNullOrWhiteSpace(Dedication);

    public static string DedicationLine => HasName
        ? $"صدقة جارية عن {Dedication}"
        : "صدقة جارية";
}
