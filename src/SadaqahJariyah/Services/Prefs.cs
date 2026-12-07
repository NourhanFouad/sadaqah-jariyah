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

    public Prefs(IJSRuntime js) => _js = js;

    public async Task LoadAsync()
    {
        if (_loaded) return;
        Reciter = await _js.InvokeAsync<string>("aj.get", "reciter", "Alafasy_128kbps");
        LastSurah = await _js.InvokeAsync<int>("aj.get", "lastSurah", 0);
        LastAyah = await _js.InvokeAsync<int>("aj.get", "lastAyah", 0);
        TafsirOpen = await _js.InvokeAsync<bool>("aj.get", "tafsirOpen", false);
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

    public async Task SetTafsirOpenAsync(bool open)
    {
        TafsirOpen = open;
        await _js.InvokeVoidAsync("aj.set", "tafsirOpen", open);
    }
}
