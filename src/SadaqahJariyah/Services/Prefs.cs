using Microsoft.JSInterop;

namespace SadaqahJariyah.Services;

/// <summary>Small, persistent user settings kept in localStorage.</summary>
public class Prefs
{
    private readonly IJSRuntime _js;
    private bool _loaded;

    public string Reciter { get; private set; } = "Alafasy_128kbps";
    public int LastSurah { get; private set; }
    public int LastAyah { get; private set; }
    public bool TafsirOpen { get; private set; }
    public int RepeatAyah { get; private set; } = 1;
    public int RepeatPasses { get; private set; } = 1;
    public int RangeFrom { get; private set; } = 1;
    public int RangeTo { get; private set; } = 1;
    public string HifzMode { get; private set; } = "listen";
    public int GapSeconds { get; private set; }

    public Prefs(IJSRuntime js) => _js = js;

    public async Task LoadAsync()
    {
        if (_loaded) return;
        Reciter = await _js.InvokeAsync<string>("aj.get", "reciter", "Alafasy_128kbps");
        LastSurah = await _js.InvokeAsync<int>("aj.get", "lastSurah", 0);
        LastAyah = await _js.InvokeAsync<int>("aj.get", "lastAyah", 0);
        TafsirOpen = await _js.InvokeAsync<bool>("aj.get", "tafsirOpen", false);
        RepeatAyah = await _js.InvokeAsync<int>("aj.get", "repeatAyah", 1);
        RepeatPasses = await _js.InvokeAsync<int>("aj.get", "repeatPasses", 1);
        RangeFrom = await _js.InvokeAsync<int>("aj.get", "rangeFrom", 1);
        RangeTo = await _js.InvokeAsync<int>("aj.get", "rangeTo", 1);
        HifzMode = await _js.InvokeAsync<string>("aj.get", "hifzMode", "listen");
        GapSeconds = await _js.InvokeAsync<int>("aj.get", "gapSeconds", 0);
        _loaded = true;
    }

    public async Task SetReciterAsync(string id)
    {
        Reciter = id;
        await _js.InvokeVoidAsync("aj.set", "reciter", id);
    }

    public async Task SetLastReadAsync(int surah, int ayah)
    {
        LastSurah = surah;
        LastAyah = ayah;
        await _js.InvokeVoidAsync("aj.set", "lastSurah", surah);
        await _js.InvokeVoidAsync("aj.set", "lastAyah", ayah);
    }

    public async Task SetRepeatAsync(int ayah, int passes, int from, int to)
    {
        RepeatAyah = ayah;
        RepeatPasses = passes;
        RangeFrom = from;
        RangeTo = to;
        await _js.InvokeVoidAsync("aj.set", "repeatAyah", ayah);
        await _js.InvokeVoidAsync("aj.set", "repeatPasses", passes);
        await _js.InvokeVoidAsync("aj.set", "rangeFrom", from);
        await _js.InvokeVoidAsync("aj.set", "rangeTo", to);
    }

    public async Task SetHifzAsync(string mode, int gapSeconds)
    {
        HifzMode = mode;
        GapSeconds = gapSeconds;
        await _js.InvokeVoidAsync("aj.set", "hifzMode", mode);
        await _js.InvokeVoidAsync("aj.set", "gapSeconds", gapSeconds);
    }

    public async Task SetTafsirOpenAsync(bool open)
    {
        TafsirOpen = open;
        await _js.InvokeVoidAsync("aj.set", "tafsirOpen", open);
    }
}
