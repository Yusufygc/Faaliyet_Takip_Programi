# Log — Kronolojik Değişiklik Kaydı

Yeni işlemler dosyanın **en üstüne** eklenir.

Bağlantılar: [[index]] | [[Rules]]

---

## [2026-12-29] UPDATE | Zaman karmaşıklığı, bellek maliyeti ve optimizasyon iyileştirmeleri

- **SQLite & sorgular (`utils.py`, `database/connection.py`, `database/repository.py`, `database/type_repository.py`, `database/discover_cache.py`, `bridges/plan_bridge.py`):** `date_prefix_range()` ile 9 `WHERE date LIKE ?` sorgusu B-Tree aralığına (`date >= ? AND date < ?`) çevrildi; `idx_activities_type_lower` ifade indeksi eklendi (`lower(type)` aramaları `SCAN` yerine `SEARCH`). `get_name_suggestions(prefix, limit=10)` SQL tarafında süzüyor (10k satırda `22.48 ms / 3,881.7 KB` -> `3.53 ms / 6.9 KB`). `ensure_type_exists()` (`INSERT OR IGNORE`) ile her yeni kayıtta oluşan sahte `UNIQUE` error traceback'leri giderildi. `PRAGMA journal_mode=WAL;` yalnız `init_db()`'de çalıştırılır. `DiscoverCache.purge_expired()` açılışta süresi dolmuş kayıtları temizler.
- **Bridge & girdi debounce (`bridges/activity_bridge.py`, `bridges/stats_bridge.py`, `qml/modals/ActivityFormModal.qml`):** `_added_keys` önbelleği yalnız `add`/`update`/`delete` sonrası sıfırlanır; `availableTypes` (+ eksik `syncTypes()` slotu) ve `availableYears` önbelleklendi; `ActivityFormModal` otomatik tamamlamaya 150 ms debounce eklendi.
- **Ağ & eşzamanlılık (`services/_base_api_service.py`, `services/cover_fetch_service.py`):** `_throttle()` kilidi uyuma öncesi bırakacak şekilde yeniden yazıldı (farklı host'lar birbirini bloklamaz). Paylaşılan `requests.Session()` (keep-alive) eklendi. `CoverFetchService` sınırlı LRU (500) ve in-flight deduplication kazandı.
- **QML bellek & büyük liste (`qml/modals/MediaPreviewModal.qml`, `qml/modals/RandomPickModal.qml`, `qml/views/CompareView.qml`):** 4 uzak `Image` bloğuna `sourceSize.width` eklendi; `CompareView` kategori başına ilk 24 rozeti gösterip `"+X daha göster"` ile açılıyor.
- **Testler:** `test_discover_bridge.py` güncellendi; `test_repositories.py` ve `test_services_core.py` içine yeni optimizasyon testleri eklendi.

---

## [2026-12-29] UPDATE | Loglama, hata ayıklama, exception hiyerarşisi ve test altyapısı güçlendirildi

- **Exception hiyerarşisi (`exceptions.py`, `services/update_service.py`, `database/connection.py`):** `AppError` artık opsiyonel `user_message` alanını taşıyor; `ConfigurationError` ve `PDFExportError` eklendi. `UpdateError` `AppError`'dan türetildi. `init_db()` hata durumunda sessizce yutmak yerine `DatabaseError` fırlatıyor. `database/connection.py` içinde `PRAGMA foreign_keys=ON;` etkinleştirildi (klasör silindiğinde `plans.folder_id` `ON DELETE SET NULL` çalışsın diye).
- **Loglama çekirdeği (`logger_setup.py`):** İdempotent `setup_logger()`, çalışma zamanı `set_debug_mode()` (`FAALIYETTAKIP_DEBUG` / `--debug`), `--windowed` güvenli konsol handler'ı, thread ve satır numaralı format, `bridges`/`database`/`services` alt logger yönlendirmesi (`update_service` ve `update_bridge` logları artık `app.log`'a akıyor) ve `SensitiveDataFilter` / `redact_text` (`api_key`, `key`, `token`, `Bearer`) eklendi.
- **Tanı ve çökme kancaları (`diagnostics.py`, `main.py`, `bridges/`, `database/`):** `sys.excepthook`, `threading.excepthook`, `faulthandler` (2 MB rotasyonlu `crash_log.txt`), `qInstallMessageHandler` (`<APP_NAME>.qt`), `engine.warnings` loglama, açılış ortam özeti eklendi. `bridges/` ve `database/` altındaki `logger.error` çağrılarına `exc_info=True` eklendi (`app_bridge.openFile` dahil).
- **Kalite ve testler (`ruff.toml`, `pytest.ini`, `tests/`):** Ruff `select = ["E9", "F", "B"]` etkinleştirildi ve 3 Bugbear bulgusu giderildi (`ActivityListModel.rowCount`, `PlanListModel.rowCount`, `_base_api_service.py` `raise ... from e`). `tests/conftest.py` içine `QSettings` INI yalıtımı ve oturum sonu geçici klasör temizliği eklendi. 4 yeni test paketi (`test_logging_and_diagnostics.py`, `test_repositories.py`, `test_services_core.py`, `test_qml_smoke.py`) eklendi (126 -> 149 test).
- Kararlı exe dosyalarına (`packaging/launcher.py`, `packaging/launcher_version_info.txt`, `build_exe.py`) ve kilit dosyalarına dokunulmadı. Opsiyonel Ayarlar "Hata Ayıklama" kartı kapsam dışı bırakıldı.

---

## [2026-10-31] UPDATE | v2.1.1: +18 onay penceresi metni sadeleştirildi

- Onay penceresi artık açık terimler (porno/hentai) yazmıyor: "+18 içerik açılırsa Keşfet'te yetişkinlere yönelik içerikler de listelenebilir. Göstermek istiyor musunuz?" (`DiscoverView.qml`). Süzme davranışı değişmedi.

---

## [2026-10-31] UPDATE | v2.1.0 yayınlandı; CI `pip-audit` bulguları bilerek açık bırakıldı

- `tools/release.py 2.1.0` -> `chore(release): v2.1.0` + `v2.1.0` etiketi. Release iş akışı yeşil: ruff + 114 test, **kararlı exe özeti CI'da yerelle aynı** (`3fba5e9b…`, kapı geçti), `FaaliyetTakip-Setup-2.1.0.exe` + `.sha256` GitHub Release'e yüklendi.
- **Bilinen kırmızı CI:** `ci.yml` içindeki `pip-audit` adımı pillow 12.3.0 (reportlab'ın geçişli bağımlılığı) için çok sayıda açık raporluyor; önerilen düzeltme sürümü 13.0.0 PyPI'da yok ve uygulama PIL kullanmıyor. Karar: adım gevşetilmedi, bulgular görünür kalır; pillow düzeltmesi çıkınca `requirements-lock.txt` güncellenip adım yeşile döner.
- QA turu bulguları (kısayol bağlaması, 404 güncelleme denetimi, dar pencere filtre çubuğu) v2.1.0 içindedir; ayrıntı yukarıdaki QA kaydında.

---

## [2026-10-31] UPDATE | QA turu: gerçek arayüz girdisiyle sınama, 3 düzeltme

Arayüz QTest sentetik fare/klavye girdisiyle (offscreen, geçici veri klasörü) 46 senaryoda sınandı: gezinme, Faaliyetler CRUD (form, silme onayı), arama/filtre/sayfalama, İstatistikler (PDF), Hedefler, Karşılaştır, Keşfet (sekmeler, çoklu tür, Anime, Yıl, +18 onayı, arama, gizle, plana ekle, önizleme, rastgele, Sana Özel, sonsuz kaydırma), Ayarlar (tema, tür, güncelleme).
- **Düzeltildi:** sol menüye bir kez tıklandıktan sonra `Ctrl+1..6` kısayolları sayfayı değiştirmiyordu (`currentIndex: sidebar.activeIndex` bağlaması `onNavigate` içindeki atamayla bozuluyordu) → `Connections { onActiveIndexChanged }` ile her zaman eşlenir.
- **Düzeltildi:** depoda hiç yayın yokken "Şimdi Denetle" `HTTP 404` hatası gösteriyordu → 404 "henüz yayın yok" sayılır, "Güncelsiniz" gösterilir.
- **Düzeltildi:** dar pencerede (1060 px) Keşfet filtre çubuğu 3 satıra çıkıyordu → daha dar kutular, "Yenile" yalnızca ikon.

---

## [2026-10-31] UPDATE | Keşfet: çoklu tür, zengin listeler, Anime/Yıl filtreleri ve +18 anahtarı

- **Çoklu tür seçici** (`GenreSelector.qml`: çip listesi + "Hepsini içersin / Herhangi biri"), genişletilmiş tür listeleri, **Anime** çipi (Film/Dizi) ve **onluk Yıl** filtresi (tarih bazlı dönemlerde pasif).
- **+18 (porno/hentai) anahtarı:** varsayılan kapalı, onaylı açılır, kalıcı; liste/arama/Sana Özel/Rastgele'de süzülür (sorgu düzeyi dışlama + öğe düzeyi `adult` bayrağı, `services/content_filter.py`).
- Mimari: `DiscoverFilters` (`services/discover_filters.py`), `_TmdbService` (film+dizi ortak gövde, tür/yıl seçiliyken `discover`), `ApiService.get_recommendations(category, period, genres, page, tr, filters)`; `DiscoverBridge` yeni durumlar (`activeGenres`, `genreMode`, `anime`, `decade`, `showAdult`) ve önbellek anahtarı genişletildi.
- Ayrıntı ve sınırlar: [[api_entegrasyonlari]]. Testler: `tests/test_content_filter.py`, `tests/test_discover_services.py`, `tests/test_discover_bridge.py` (112 test).

---

## [2026-10-31] UPDATE | Keşfet: arama, plana ekle, gizle, sana özel, yayın sağlayıcı/fragman, sırala/filtre

- **Arama** (kategori içinde başlık/yazar), **Plana ekle** (Hedefler > "Keşfet Listem", tekrar eklemez), **İlgilenmiyorum** (kalıcı gizleme; Ayarlar > Gizlenen Öneriler'den geri alınır),
  **Sana Özel** dönemi (yüksek puanlı faaliyetlere göre; Film/Dizi/Oyun), önizlemede **Nerede izlenir** + **Fragmanı İzle** / **Resmi Site** / **Open Library'de Aç**, oyunda **satış noktaları**.
- **Sırala** (varsayılan, puan, yıl, ad) ve **En düşük puan** yüklenen sonuçlar üzerinde (istemci tarafı, önbelleği bozmaz); oyunlarda **Platform** filtresi (API'ye gider); `GridView` sonuna gelince **otomatik sonraki sayfa**;
  filtre çubuğu `Flow` (dar pencerede satır kırar).
- Mimari: `DiscoverBridge` yeniden düzenlendi (`FetchRecommendationsWorker` artık bir `fetch_fn` çalıştırır; önbellek anahtarı sorgu + platform içerir); `database/hidden_repository.py`, `utils.norm_key`, `ActivityRepository.get_top_titles`, `IconButton.qml`.
- Detaylar ve API notları: [[api_entegrasyonlari]]. Testler: `tests/test_discover_bridge.py`, `tests/test_discover_services.py`.

---

## [2026-10-31] UPDATE | Tema duyarlı yazı renkleri (açık/koyu tema okunabilirliği)

- `Theme.qml`: `textMuted` kontrastı yükseltildi (koyu `#8FA0B8`, açık `#5B6B80`; WCAG ≥ 4.5:1); okunabilir vurgu metin renkleri eklendi (`warningText`, `successText`, `dangerText`, `accentText`, `infoText`: açık temada koyu, koyu temada parlak ton);
  `readableOn(renk)` (yarı saydam zemin üstü yazı) ve `textOnFilled(renk)` (opak zemin üstü yazı, luminance'a göre koyu/beyaz) işlevleri.
- `Badge.qml`: yazı rengi artık tema duyarlı (önceden ham `badgeColor`: açık temada sarı/yeşil/gri rozetler okunmuyordu). Poster üstündeki kategori rozetleri (`Keşfet`, `Faaliyetler` grid) `filled` (opak, parlak).
- Metin olarak kullanılan `Theme.warning/success/danger/accent` kullanımları `*Text` tonlarına çevrildi; yıldız glifleri (dekoratif) ve opak koyu rozet üstü yıldızlar eski renkte kaldı.
- Önizleme penceresi ayrıntı satırları: etiket `textSecondary`, değer `textPrimary`, yazı 13 px (önceden 11 px muted). Keşfet kart açıklaması 11 px.

---

## [2026-10-31] UPDATE | Keşfet sayfası hata düzeltmeleri ve iyileştirmeleri

- **Çift kayıt:** "Faaliyetlerime Ekle" artık kaydı doğrudan eklemiyor; yalnızca önceden doldurulmuş ekleme formunu açıyor (kayıt formdan, yerel tarihle yapılır). Önceden hem DB'ye ekleniyor hem form açılıyordu; ayrıca `toISOString` UTC tarihi yüzünden 00:00-03:00 arası bir gün geri tarih yazılıyordu.
- **Ayarları Aç:** boş sonuç ekranındaki buton `sidebar` kimliğine erişemiyordu (ReferenceError); `openSettingsRequested` sinyali ile `Main.qml` yönlendiriyor.
- **Eksik anahtar:** `DiscoverBridge.missingKey` (sonuç boşken TMDB/RAWG anahtarı yoksa adı); boş ekran hangi anahtarın eksik olduğunu söyler, anahtar sorun değilse "Yenile" önerir.
- **Zaten ekli:** `ActivityBridge.hasActivity(ad, tür)` (Türkçe harf ve büyük/küçük harf duyarsız, liste yenilenince sıfırlanan önbellek); kartta "Faaliyetlerinde var" rozeti ve "Tekrar Ekle" düğmesi.
- **Dönemler:** kategoriye göre adlar (`PERIOD_NAME_OVERRIDES`: Mutlaka Oynanmalı/Okunmalı, kitapta yıl bazlı adlar) ve kitapta "Yakında Gelecekler" çıkarıldı (`PERIOD_EXCLUDED`); dönem kutusu köprüdeki `activePeriod` ile senkron (kategori değişince eski dönem kalıp kutu başa dönmüyor). Puanı olmayan kartta "-" yerine rozet gizlenir.
- **Önbellek:** aynı (kategori, dönem, tür, TR, sayfa) için sonuç 10 dk bellekte; kategori/filtre geri dönüşünde API'ye gidilmez, **Yenile** önbelleği atlar (`refresh()`).
- Kart düzeni: açıklama sabit 2 satır yüksekliği (düğmeler hizalı), bilgi alanı 132 px. Testler: `tests/test_discover_bridge.py`.

---

## [2026-10-31] UPDATE | Keşfet grid boşluğu giderildi, kitap kaynağı Google Books -> Open Library

- **Keşfet grid:** Faaliyetler sayfasındaki gibi dinamik `cellWidth` (sütun sayısı genişliğe göre), kartlar tüm genişliği doldurur; afiş `PreserveAspectCrop`.
- **Kitap:** Google Books anahtarsız kullanımda günlük kota hatası (429) veriyordu. `BookApiService` ve kapak servisi Open Library'ye taşındı (anahtar gerekmez);
  Ayarlar'daki Google Books anahtar alanı, `hasGoogleBooksKey` ve `KEYRING_KEY_GOOGLE_BOOKS` kaldırıldı. "Türk Klasikleri" türü (sonuç vermiyordu) kaldırıldı; "TR Türkçe Yapımlar" kutusu kitapta da görünür.
  Ayrıntı: [[api_entegrasyonlari]].
- `_BaseApiService` isteklere `User-Agent: FaaliyetTakip/<sürüm>` ekler (Open Library istemci tanımı ister).

---

## [2026-10-31] INGEST | Sürümleme, paketleme ve uygulama içi güncelleme sistemi kuruldu

`D002-HazirPromptlar/Prod hazırlığı` rehberleri okundu; P029 (TabScreen USB) birebir örnek alındı, P008 ve P020 (GitClean Archiver) karşılaştırıldı.
- **Sürüm:** tek kaynak `version.py` (`constants.VERSION` buradan okur); `tools/release.py X.Y.Z` sürüm yükseltir, commit + etiket oluşturur, **push etmez**.
- **Paketleme:** `build_exe.py` (PyInstaller `--onedir`, kararlı exe, `packaging/launcher.py`, `SOURCE_DATE_EPOCH`, özet kapısı `packaging/launcher.sha256`),
  `build_installer.py` (Inno `packaging/FaaliyetTakip.iss` + `.sha256` + yerel deneme), `build_verify.py`. Eski `FaaliyetTakip.spec`, `installer/FaaliyetTakip.iss` ve Nuitka tabanlı `setup.bat` yerini bu akışa bıraktı (`setup.bat` hâlâ dosya olarak duruyor, kullanılmıyor).
  Kullanılmayan Qt parçaları budandı (`dist/` 443 MB -> 187 MB, kurulum dosyası 45.9 MB). Inno `AppId` eski kurulumla aynı tutuldu (üstüne yükseltir).
- **Güncelleme:** `services/update_service.py`, `bridges/update_bridge.py`, `qml/modals/UpdateModal.qml`, Ayarlar sayfasında "Güncellemeler" kartı; açılışta 3 sn sonra denetim.
- **CI:** `.github/workflows/ci.yml` (ruff, pytest, pip-audit) ve `release.yml` (`v*` etiketi: sürüm denetimi, test, kapı, kurulum dosyası, `gh release create`). `requirements-lock.txt` geçişli sürümleri sabitler.
- **Veri yalıtımı:** `utils.get_user_data_dir()` (`FAALIYETTAKIP_HOME` ile geçici klasör) — testler ve deneme gerçek `faaliyetler.db`'ye dokunmaz (`tests/conftest.py`).
- **Doğrulandı (yerel):** iki derleme aynı exe özetini verdi; exe ve sessiz kurulum + kaldırıcı bu makinede başarılı; 55 test + ruff yeşil. **Doğrulanmadı:** CI özetinin yerelle aynı olması, gerçek Release ve güncelleme zinciri (henüz etiket atılmadı).
- Sayfalar: [[exe-dagitim-rehberi]], [[surum-yayinlama]], [[guncelleme-sistemi]].

---

## [2026-10-31] UPDATE | Native title bar, tema sabitleme, grid düzeltmesi, açılış optimizasyonu

- **Native title bar:** `FramelessWindowHint` ve `qml/components/TitleBar.qml` kaldırıldı.
- **Tema:** `SettingsBridge` açılışta ve `setTheme()` içinde `QStyleHints.setColorScheme()`
  ile Qt renk şemasını uygulamanın kayıtlı temasına sabitliyor (Windows sistem teması
  izlenmiyor, native bar da seçili temaya uyuyor). `Theme.qml` `Behavior`'ları
  `animEnabled` bayrağına bağlı; `Main.qml` 600 ms sonra açıyor → açılışta renk animasyonu yok.
- **Grid (Faaliyetler):** `cellWidth` genişliğe göre dinamik (sağda boşluk yok), kapak
  `PreserveAspectCrop` + `sourceSize.width: 430`.
- **Performans:** `requests` ve `reportlab` import'ları kullanım noktasına taşındı
  (modül import süresi ~0.52 sn → ~0.20 sn); `keyring` sorgusu `SettingsView` ilk oluşturulunca
  yapılıyor; İstatistik/Hedef/Keşfet/Karşılaştır/Ayarlar sayfaları `Loader` ile ilk ziyarette oluşturuluyor.

---

## [2026-09-23] LINT | Ölü kod temizliği — ~7500 satır kaldırıldı

Tam repo taraması ile tespit edilen ölü/kullanılmayan kod temizlendi:
- **`controllers/` (9 dosya), `views/` (36 dosya), `styles/` (10 dosya)** — PyQt5
  döneminden kalma, QML geçişinden sonra hiçbir yerden import edilmeyen eski
  widget tabanlı arayüz tamamen silindi (git geçmişinde duruyor, gerekirse
  eski commit'lerden geri bakılabilir).
- **`services/icon_service.py`** — referanssız; bağımlılığı olan `qtawesome`
  paketi zaten requirements.txt'de yoktu.
- **`database/recommendation_repository.py`** — `discover_bridge.py` artık
  DB önbelleği kullanmıyor, doğrudan API'ye gidiyor. README'deki "API
  sonuçları 7 gün önbelleğe alınır" ifadesi de bu yüzden güncellendi/kaldırıldı.
- **`utils_markdown.py`**, `utils.py`'deki `extract_year_month()` — referanssız.
- **Bridge'lerde bağlanmamış property/slot'lar** kaldırıldı: `activity_bridge.py`
  (`get_activity_at`, `searchTerm`/`typeFilter`/`dateFilter` property'leri,
  `setPage`, `setPageSize`, `getTypes`), `app_bridge.py` (`appVersion`),
  `compare_bridge.py` (`periodA`/`periodB`), `discover_bridge.py`
  (`activePeriod`), `plan_bridge.py` (`scopeFilter`/`statusFilter`,
  `updateFolder` — ardından `PlanRepository.update_folder()` de dead oldu,
  o da kaldırıldı), `stats_bridge.py` (`monthlyDistribution`/`heatmapData` —
  bunları besleyen `ActivityRepository.get_daily_activity_counts()` sorgusu
  da her `loadStats()` çağrısında boşuna çalışıyordu, kaldırıldı).
- **Gizli gerçek hata:** `settings_bridge.py`'deki `renameType()` slotu
  `TypeRepository`'de var olmayan `rename_type()` metodunu çağırıyordu
  (doğrusu `update_type()`). QML'den hiç çağrılmadığı için sorun
  çıkarmıyordu; slot tamamen kaldırıldı (kullanılmayan + bozuk).

Her adımdan sonra `python main.py` temiz başlangıç + `pytest tests/` (5/5)
ile doğrulandı.

## [2026-09-23] FIX | API anahtarları artık arayüzde düz metin olarak kalmıyor

`SettingsBridge` (`bridges/settings_bridge.py`) TMDB/RAWG/Google Books anahtarlarının
gerçek değerini artık QML katmanına hiç göndermiyor — `tmdbKey`/`rawgKey`/`googleBooksKey`
string property'leri kaldırıldı, yerine `hasTmdbKey`/`hasRawgKey`/`hasGoogleBooksKey`
boolean'ları geldi. `SettingsView.qml`'de input alanları artık kayıtlı anahtarla önceden
doldurulmuyor (sadece "✓ Kayıtlı" rozeti + placeholder gösteriliyor), kaydedince alan
temizleniyor. Depolama zaten OS Keyring üzerinden şifreliydi (Windows DPAPI / Credential
Manager) — bu değişmedi; asıl sorun anahtarın QML text field'ında düz metin olarak
"kalması"ydı. Gerçek değerler hâlâ yalnızca `services/_base_api_service.py` tarafından
doğrudan keyring'den okunuyor, `SettingsBridge` üzerinden hiç geçmiyor.

## [2026-09-23] FEAT | Keşfet, Karşılaştırma ve İstatistik sayfalarında kapsamlı redesign

Tek oturumda birbirini izleyen bağımsız kullanıcı istekleriyle yapıldı:
- **Keşfet** (`DiscoverView.qml`, `discover_bridge.py`, `services/*_api_service.py`): ilk
  açılışta veri gelmeme hatası (eksik `Component.onCompleted`) düzeltildi; kart taşmaları
  (buton/açıklama kırpılması) giderildi; tıklanan içerik için zengin API detaylarını
  gösteren `MediaPreviewModal.qml` eklendi (TMDB `append_to_response=credits`, RAWG ve
  Google Books detay uçları — `fetch_details()` her serviste); `RandomPickModal.qml`'deki
  bozuk yükseklik hesaplaması düzeltildi; "Daha Fazla Yükle" sayfalama eklendi (`loadMore`,
  `hasMore`).
- **Karşılaştırma** (`CompareView.qml`, `ComparePanel.qml` [yeni], `compare_bridge.py`):
  sayfa sıfırdan tasarlandı — iki bağımsız panel (her biri kendi ay/yıl seçimiyle), tür
  bazlı kolonlar, kolonlarda tek sayı yerine faaliyet isimleri alt alta listeleniyor,
  kolonlar pencereye orantılı yayılıp gerekirse yatay kaydırıyor, kısa kesilen isimlerde
  `ToolTip` var.
- **İstatistikler** (`StatsView.qml`, `CategoryMonthHeatmap.qml` [yeni]): eski dar "Zamana
  Göre Kategori Payı" streamgraph'ı (`CategoryTimelineChart.qml`, silindi) yerine tam
  genişlikte Kategori × Ay ısı haritası kondu; pasta grafiği + liste artık kendi bloğunda
  ortalanıyor. Backend değişmedi (`monthlyCategoryDistribution` zaten uygun şekildeydi).
- **Genel UI temizliği:** başlık çubuğundan emoji + "FaaliyetTakip" yazısı kaldırıldı,
  sidebar'dan "Modern QML Edition" kaldırıldı, Ayarlar'dan "Uygulama Bilgileri" kaldırıldı,
  Tür Yönetimi + API Anahtarları kutucukları yan yana ve eşit boyutlu yapıldı.
- Ardından çalıştırılan `/code-review`: iki yarış durumu (Keşfet'te `loadMore` /
  `fetchItemDetails` stale-response) istek sıra numarası (`_request_seq` / `_details_seq`)
  ile, `ComparePanel.qml`'de kullanıcı seçiminde kopan ComboBox `currentIndex` binding'i
  `Connections` ile elle senkronlayarak, `TypeRepository.get_all_types()`'daki her
  çağrıda tekrarlanan gereksiz tablo-varlık kontrolü kaldırılarak düzeltildi.

**Not:** Bu wiki hâlâ PyQt5 dönemine ait eski mimari sayfaları içeriyor
(`mimari_genel_bakis.md`, `ui_katmani.md`, `kontrolcüler.md`, `Rules.md`'deki "UI
framework: PyQt5" notu) — proje PySide6 + QtQuick/QML + Bridge mimarisine geçeli birkaç
commit oldu ama bu sayfalar o geçişte güncellenmemiş. Kapsamlı bir [LINT] geçişi önerilir.

## [2026-06-28] FIX | RecommendationController başlatma hatası giderildi

`ActivityRepository` üzerinde `get_setting` çağrısı `AttributeError` atıyordu.
`TypeRepository` + keyring öncelikli okuma ile düzeltildi (`MainController` ile tutarlı).
Lint sırasında tespit edilmişti ([[kontrolcüler]] sayfasında belgelenmişti).

## [2026-06-28] LINT | Wiki sağlık kontrolü — 4 sorun düzeltildi

- `ui_katmani.md` → `[[modeller]]` bağlantısı eklendi (Plans sayfası Folder modeli kullanıyor)
- `servisler.md` → `[[veritabani]]` bağlantısı eklendi (recommendation_cache referansı var)
- `kontrolcüler.md` → `RecommendationController` bölümü tam metod listesiyle genişletildi
- `index.md` → `[[modeller]]` linki "Mimari & Genel"den "Veri Katmanı"na taşındı
- Ek bulgu: `RecommendationController` API anahtarlarını DB'den okurken `MainController` keyring kullanıyor — keyring migration sonrası bu path boş dönebilir ([[kontrolcüler]] sayfasında not var)

## [2026-06-28] INIT | Wiki sistemi kuruldu

Proje için `docs/wiki/` tabanlı LLM hafıza sistemi oluşturuldu. Tüm temel sayfalar ilk kez yazıldı:
- [[Rules]] — çalışma anayasası
- [[mimari_genel_bakis]] — 3 katmanlı MVC mimarisi
- [[veritabani]] — SQLite şeması ve repository pattern
- [[api_entegrasyonlari]] — TMDB, RAWG, Google Books
- [[modeller]] — Activity, Plan, Folder, ActivityFilter dataclass'ları
- [[ui_katmani]] — PyQt5 sayfa yapısı
- [[servisler]] — api_service, pdf_service, recommendation_config
- [[kontrolcüler]] — MainController, RecommendationController, DbWorker
- [[index]] — içerik haritası
