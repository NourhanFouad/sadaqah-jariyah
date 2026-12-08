using System.Net.Http.Json;
using System.Text;
using System.Text.RegularExpressions;
using SadaqahJariyah.Models;

namespace SadaqahJariyah.Services;

/// <summary>
/// Loads the JSON content that ships with the site (wwwroot/data) and keeps it
/// in memory so moving between pages does not re-download anything.
/// </summary>
public class ContentService
{
    private readonly HttpClient _http;
    private readonly Dictionary<string, object> _cache = new();

    public ContentService(HttpClient http) => _http = http;

    private async Task<T> GetAsync<T>(string path) where T : class, new()
    {
        if (_cache.TryGetValue(path, out var cached) && cached is T typed)
            return typed;

        var value = await _http.GetFromJsonAsync<T>(path) ?? new T();
        _cache[path] = value;
        return value;
    }

    public Task<List<SurahIndexItem>> GetSurahIndexAsync() =>
        GetAsync<List<SurahIndexItem>>("data/quran-index.json");

    public Task<Surah> GetSurahAsync(int number) =>
        GetAsync<Surah>($"data/quran/{number:000}.json");

    public Task<HadithDoc> GetHadithAsync() => GetAsync<HadithDoc>("data/hadith.json");

    public Task<SeerahDoc> GetSeerahAsync() => GetAsync<SeerahDoc>("data/seerah.json");

    public Task<List<ProphetIndexItem>> GetProphetIndexAsync() =>
        GetAsync<List<ProphetIndexItem>>("data/prophets/index.json");

    public Task<ProphetDoc> GetProphetAsync(string id) =>
        GetAsync<ProphetDoc>($"data/prophets/{id}.json");

    public Task<List<ProphetUnrouted>> GetProphetUnroutedAsync() =>
        GetAsync<List<ProphetUnrouted>>("data/prophets/unrouted.json");

    public Task<AdhkarDoc> GetAdhkarAsync() => GetAsync<AdhkarDoc>("data/adhkar.json");

    public Task<List<SearchEntry>> GetQuranSearchAsync() =>
        GetAsync<List<SearchEntry>>("data/search-quran.json");

    /// <summary>Warms the browser cache with every surah file, for offline reading.</summary>
    public async Task<int> PrefetchQuranAsync(IProgress<int>? progress = null)
    {
        var index = await GetSurahIndexAsync();
        var done = 0;
        foreach (var s in index)
        {
            try
            {
                await GetSurahAsync(s.Number);
            }
            catch
            {
                // keep going; a single failure should not stop the download
            }
            done++;
            progress?.Report(done);
        }
        return done;
    }

    // ---- Arabic normalisation used by the client-side search ----
    private static readonly Regex Diacritics =
        new("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640\u08D3-\u08FF]", RegexOptions.Compiled);

    public static string Normalize(string text)
    {
        if (string.IsNullOrEmpty(text)) return "";
        var t = Diacritics.Replace(text, "");
        t = t.Replace('\u0623', '\u0627').Replace('\u0625', '\u0627').Replace('\u0622', '\u0627');
        t = t.Replace('\u0649', '\u064A').Replace('\u0629', '\u0647');
        var sb = new StringBuilder(t.Length);
        foreach (var ch in t)
        {
            var cat = char.GetUnicodeCategory(ch);
            if (cat == System.Globalization.UnicodeCategory.NonSpacingMark) continue;
            sb.Append(ch);
        }
        return Regex.Replace(sb.ToString(), "\\s+", " ").Trim();
    }
}
