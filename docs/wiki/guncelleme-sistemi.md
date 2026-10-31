# Uygulama İçi Güncelleme

GitHub Releases denetimi, doğrulamalı indirme ve sessiz kurulumla kendini güncelleyen uygulama akışı.

Bağlantılar: [[index]] | [[log]] | [[surum-yayinlama]] | [[exe-dagitim-rehberi]]

Paketlenmiş uygulama açılışta GitHub Releases'te yeni sürüm arar; varsa "Yeni sürüm var" penceresi çıkar. **Güncelle** denince kurulum dosyası indirilir, doğrulanır,
uygulama kapanır ve kurulum dosyası sessiz kurulumla üstüne yazar; uygulama kendiliğinden yeniden açılır. Desen P029 (TabScreen USB) ve P020 (GitClean Archiver) projelerinden uyarlandı
(`services/update_service.py`, `bridges/update_bridge.py`, `qml/modals/UpdateModal.qml`, `packaging/FaaliyetTakip.iss`).

## Akış

1. **Yayın:** `vX.Y.Z` etiketi push edilince `.github/workflows/release.yml` testleri koşar, `FaaliyetTakip-Setup-X.Y.Z.exe` ve `.sha256` dosyalarını üretip Release olarak yükler ([[surum-yayinlama]]).
2. **Denetim:** `UpdateBridge.startupCheck()` pencere çizildikten 3 sn sonra `run()` içinden çağrılır (`create_qml_app` içinde değil: testler ağa çıkmasın). Ağ yoksa ya da hata olursa sessiz geçer;
   Ayarlar → Güncellemeler'deki **Şimdi Denetle** her sonucu gösterir. Kapatma: Ayarlar → Güncellemeler kartında onay kutusu ya da `FAALIYETTAKIP_NO_UPDATE_CHECK=1`.
3. **Karşılaştırma:** `update_service.release_to_update()` `releases/latest` etiketini `version.py` sürümüyle sayısal karşılaştırır. Ön sürüm ve taslak yok sayılır.
4. **İndirme:** **Güncelle** → arka plan iş parçacığı (`DownloadWorker`), ilerleme çubuğu. Boyut ve SHA-256 doğrulanır: özet GitHub'ın asset `digest` alanından, yoksa Release'teki `.sha256` dosyasından alınır;
   ikisi de yoksa güncelleme **reddedilir**. Uyuşmazlıkta dosya silinir. İndirme klasörü `%TEMP%\FaaliyetTakipUpdate`.
5. **Kurulum:** `/SILENT /SUPPRESSMSGBOXES /CLOSEAPPLICATIONS /LOG=<klasör>\install.log` ile bağımsız süreç başlatılır (kabuk yok), `quitRequested` ile uygulama kapanır.
   `packaging/FaaliyetTakip.iss` içindeki `Check: RelaunchAfterUpdate` kurulumdan sonra uygulamayı yeniden açar (`/VERYSILENT` olan derleme sonrası denemede açmaz).

### Windows başlatmayı engellerse

`launch_installer` önce doğrudan süreç oluşturur (`CreateProcess`), `WinError 4551` (Akıllı Uygulama Denetimi) gelirse Gezgin'in çift tıklama yolunu (`ShellExecute`) dener; ikisi de engellenirse
`InstallerBlockedError` fırlatır. `UpdateBridge` bu durumda **otomatik yeniden dener**: 15 sn aralıkla en çok 40 kez (10 dk), pencerede "Windows bekleniyor…" yazar ve **Beklemeyi Bırak** düğmesi çıkar; engel kalkınca kurulum kendiliğinden başlar ve uygulama kapanır (tam otomatik yol). Süre dolarsa ya da kullanıcı beklemeyi bırakırsa dosya **Gezgin'de seçili gösterilir** ve pencere şunu yazar: "Windows kurulum dosyasını şimdilik engelledi... çift tıklayarak kurabilirsiniz;
olmazsa birkaç dakika sonra yeniden deneyin" (**Sürüm Sayfası** düğmesi de çıkar). Yani otomatik yol engellenirse akış elle kuruluma (indir, çift tıkla) düşer. Neden (P020 gözlemi): 2026-10-11'de CI'da derlenen v2.1.1 kurulum dosyası
uygulamadan başlatılınca engellendi (olay 3077, başlatan süreç kurulu `FaaliyetTakip.exe`); yaklaşık 10 dakika sonra **aynı dosya** (aynı SHA-256) hem Gezgin'den hem `CreateProcess` ile başladı ([[exe-dagitim-rehberi]]). Kararlı exe sonrası (P020 v2.1.4, v2.1.5) bu yola girilmedi.

## Katmanlar

`UpdateModal.qml` → `UpdateBridge` (`bridges/update_bridge.py`) → `update_service` (`services/update_service.py`; projeden bağımsız, `ProjectService` kullanmaz).
Tercihler ayrı dosyada (`%LOCALAPPDATA%\FaaliyetTakip\updates.json`: açılış denetimi, atlanan sürüm).

## Güvenlik

- İndirme adresi yalnızca `https://github.com/<depo>/releases/download/...` olabilir; yönlendirme yalnızca `github.com` / `*.githubusercontent.com` adreslerine kabul edilir.
- Kurulum dosyası adı sıkı desene uymalı (`FaaliyetTakip-Setup-X.Y.Z.exe`); başka ad indirilmez ve başlatılmaz.
- Boyut sınırı 400 MB; sürüm notu düz metin gösterilir; yanıt boyutu ve süre sınırlıdır; kimlik bilgisi gönderilmez.
- **Sınır:** özet GitHub'dan gelir; GitHub hesabı ele geçirilirse sahte dosya + sahte özet yayınlanabilir (imza olmadığından fark yakalanamaz). Bu risk imzasız dağıtımın doğasıdır.
- Windows Akıllı Uygulama Denetimi imzasız kurulum dosyasını engelleyebilir; bu durumda indirme tamamlanır ama kurulum başlamaz ([[exe-dagitim-rehberi]]).

## Sınırlar

- Yalnızca Windows.
- **Bu projede henüz gerçek Release ile doğrulanmadı:** ilk etiketten sonra ikinci bir sürümle güncelleme zinciri (pencere, indirme, sessiz kurulum, yeniden açılış) denenmeli. Birim testleri (`tests/test_update_service.py`, `tests/test_update_bridge.py`) güvenlik kurallarını ve durum makinesini ağsız doğrular. P020'de bu zincir 2026-10-12'de v2.1.4 -> v2.1.5 ile doğrulandı.
- İndirme sürerken pencere kapatılamaz; iptal düğmesi yok.
- Engelin kalkması zamana ya da başlatan sürece bağlı olabilir; hangisi olduğu ayrıştırılamadı (P020 gözlemleri: v2.1.1 ~10 dk, v2.1.2 birkaç dk, v2.1.3 ~1 dk; son güncellemede hiç engel olmadı). Otomatik yeniden deneme bu gözlemlere dayanır; engel sürerse kullanıcı dosyayı elle çalıştırır.
- Her sürümde yeni olan tek çalıştırılabilir dosya Inno kurulum dosyasıdır (exe kararlıdır); bu yüzden engel ihtimali tümüyle yok değildir. Ayrıntı, kökler ve alternatifler: [[exe-dagitim-rehberi]].
