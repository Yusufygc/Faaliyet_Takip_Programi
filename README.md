# 📊 Faaliyet Takip Programı

Kişisel aktivitelerinizi (Film, Dizi, Oyun, Kitap, Kurs, Şehir) takip etmenizi, istatistiklerinizi ve yıllık hedeflerinizi izlemenizi, dönemleri karşılaştırmanızı ve kişiselleştirilmiş içerik önerileri almanızı sağlayan modern bir masaüstü uygulaması.

![Sürüm](https://img.shields.io/badge/s%C3%BCr%C3%BCm-2.2.1-blue.svg)
![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![PySide6](https://img.shields.io/badge/PySide6-QtQuick%2FQML-green.svg)
![SQLite](https://img.shields.io/badge/SQLite-3-orange.svg)
![License](https://img.shields.io/badge/License-MIT-purple.svg)

---

## 📸 Ekran Görüntüleri

### Faaliyetler (Liste Görünümü)
![Faaliyetler Liste Görünümü](screenshots/faaliyetler.png)

### Faaliyetler (Grid Görünümü)
![Faaliyetler Grid Görünümü](screenshots/faaliyetler-grid.png)

### İstatistikler & Trend Paneli
![İstatistikler ve Trend Paneli](screenshots/istatistikler.png)

### Listem — Sırada & Canlı Yıllık Hedefler
![Listem ve Canlı Yıllık Hedefler](screenshots/listem.png)

### Keşfet & Öneriler (Vitrin)
![Keşfet ve Öneriler Vitrin](screenshots/kesfet.png)

### Dönem Karşılaştırma
![Dönem Karşılaştırma](screenshots/karsilastir.png)

### Ayarlar
![Ayarlar](screenshots/ayarlar.png)

---

## ✨ Özellikler

### 📝 Faaliyet Yönetimi (`Faaliyetler`)
- **Kapsamlı Kayıt:** Film, Dizi, Oyun, Kitap, Kurs ve Şehir varsayılan türleri ile kendi özel kategorilerinizi ekleme/silme
- **Liste & Grid Görünümü:** Satır bazlı liste veya kapak odaklı kart görünümü arasında anında geçiş
- **Kapak Görselleri:** Kategoriye özel varsayılan kapaklar ve uygun içeriklerde otomatik kapak görseli çekme
- **Puanlama & Notlar:** 1–10 arası puanlama ve detaylı yorum desteği
- **Tarih Aralığı:** Entegre takvim seçiciyle (`DatePickerField`) başlangıç ve bitiş tarihi takibi
- **Hızlı Arama & Filtreleme:** Türkçe karakterlere duyarlı büyük/küçük harf duyarsız arama, tür/dönem filtresi, başlık otomatik tamamlama ve sayfalama

### 📊 İstatistikler & Trend Paneli (`İstatistikler`)
- **KPI Özet Kartları:** Toplam faaliyet, ortalama puan ve en aktif kategori gibi anlık özetler
- **Görsel Grafikler:** Kategori pasta grafiği, Kategori × Ay ısı haritası ve yıllık zaman serisi trend grafiği
- **Dönemsel Gezinme:** Aylık, Yıllık veya Tüm Zamanlar kapsamı; dönem ileri/geri adım kontrolleri
- **Kategori Detayı:** Kategoriye tıklayarak ilgili faaliyetlerin detay penceresini açma
- **Entegre PDF Raporu:** Aylık, Yıllık veya Tüm Zamanlar bağımsız kapsam seçimi, özelleştirilebilir rapor başlığı ve kayıt yolu ile Türkçe karakter destekli (`DejaVuSans`) A4 çıktı

### 🎯 Listem — Sırada & Canlı Yıllık Hedefler (`Listem`)
- **İzleme / Okuma / Oynama Listesi:** Klasörlerle düzenleme ("Keşfet Listem" dahil), aylık/yıllık kapsam ve öncelik seviyeleri (Düşük, Orta, Yüksek)
- **Hızlı Durum Akışı:** Tek tıkla durum geçişi (`Sırada` → `Devam` → `Tamamlandı`) ve tamamlanan öğeyi doğrudan Faaliyetlere dönüştürme
- **Canlı Yıllık Hedefler:** Yıl ve kategori bazında tamamlanan faaliyetlerden otomatik beslenen hedef takibi

### 🚀 Keşfet & Öneriler (`Keşfet`)
- **Vitrin Modu (Kişisel Öneri Motoru):** Yüksek puan verdiğiniz faaliyetlerden çıkarılan zevk profiline göre kişiselleştirilmiş yatay öneri şeritleri
- **Katalog & Arama:** Film, Dizi, Oyun (yatay oyun kartları) ve Kitap kategorilerinde başlık/yazar araması; sonsuz kaydırma ile otomatik sayfalama
- **Dönemler:** Sana Özel, Bu Ayın Trendleri *(Kitap: Bu Yılın Öne Çıkanları)*, Yeni Çıkanlar *(Kitap: Son 2 Yılın Kitapları)*, Tüm Zamanların En İyileri, Mutlaka İzlenmeli / Oynanmalı / Okunmalı, Kült Klasikler, Gizli Hazineler, Geçen Yılın Efsaneleri ve Yakında Gelecekler *(Kitap hariç)*
- **Gelişmiş Filtreler:**
  - Çoklu tür seçimi (*Hepsini içersin* / *Herhangi biri*)
  - Anime filtresi (Film/Dizi)
  - Onluk yıl filtresi (`2020'ler` – `1980 öncesi`)
  - Oyun platform filtresi (PC, PlayStation 5, PlayStation 4, Xbox Series X/S, Xbox One, Nintendo Switch)
  - **🇹🇷 Türkçe Yapımlar** filtresi
  - İstemci tarafı sıralama & en düşük puan filtresi
  - Onaylı **+18 içerik** anahtarı (varsayılan kapalı)
- **🎲 Rastgele Seçici:** Katalogdan veya doğrudan **Listem'den** tek tıkla rastgele seçim
- **🖼️ Zengin Önizleme:** Karta tıklayınca oyuncular/ekip, tür, süre, nerede izlenir / oyun mağazaları, fragman ve resmi site / Open Library bağlantıları
- **Liste & Gizleme Entegrasyonu:** "Faaliyetlerinde var" rozeti, tek tıkla Faaliyetlere veya Listem'e ekleme, "İlgilenmiyorum" ile kalıcı gizleme *(Ayarlar'dan geri alınabilir)*

### 📈 Dönem Karşılaştırma (`Karşılaştır`)
- **Bağımsız Dönem Seçimi:** İki farklı dönemi (aylık veya yıllık) yan yana karşılaştırma ve tek tıkla takas
- **Görsel Fark Analizi:** Kelebek grafiği (`CompareButterflyChart`), adet/yüzde/puan farkları, kategori filtresi ve genişletilebilir faaliyet rozetleri

### 🎨 Arayüz, Kısayollar ve Güncelleme (`Ayarlar`)
- **Linear/Obsidian Esintili Tema:** Koyu ve Açık tema desteği (native Windows başlık çubuğuyla uyumlu)
- **Klavye Kısayolları:** `Ctrl+N` (yeni faaliyet), `Ctrl+1`–`Ctrl+6` (sayfalar arası hızlı geçiş)
- **Güvenli Anahtar Yönetimi:** API anahtarları `keyring` ile işletim sisteminin kasasında şifreli saklanır ve arayüzde tekrar düz metin gösterilmez
- **Uygulama İçi Güncelleme:** GitHub Releases üzerinden SHA-256 doğrulamalı sürüm denetimi ve güncelleme

---

## 🛠️ Kurulum

### Seçenek 1: Windows Kurulum Dosyası (Önerilen)
[GitHub Releases](https://github.com/Yusufygc/Faaliyet_Takip_Programi/releases) sayfasından `FaaliyetTakip-Setup-<sürüm>.exe` dosyasını indirip kurabilirsiniz. Her yayınla birlikte doğrulama için `.sha256` özet dosyası da paylaşılır.

### Seçenek 2: Kaynak Koddan Çalıştırma

**Gereksinimler:** Python 3.10 veya üzeri, `pip`.

```bash
git clone https://github.com/Yusufygc/Faaliyet_Takip_Programi.git
cd Faaliyet_Takip_Programi

# Sanal ortam oluşturma ve etkinleştirme
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Bağımlılıkları yükleme ve başlatma
pip install -r requirements.txt
python main.py
```

### API Anahtarlarını Ayarlama (İsteğe Bağlı, Keşfet için)
`.env` dosyası **kullanılmaz**. Anahtarlar uygulama içinden **Ayarlar → API Anahtarları** bölümünden girilir ve işletim sisteminin güvenli kasasında (Windows Credential Manager / macOS Keychain / Linux Secret Service — Python `keyring` paketi üzerinden) şifreli olarak saklanır; arayüzde tekrar düz metin olarak gösterilmez.

- **TMDB** (Film & Dizi): [https://www.themoviedb.org/settings/api](https://www.themoviedb.org/settings/api)
- **RAWG** (Oyun): [https://rawg.io/apidocs](https://rawg.io/apidocs)
- **Open Library** (Kitap): API anahtarı gerektirmez (ücretsiz)

---

## 🧪 Geliştirme, Test ve Paketleme

```bash
# Geliştirme araçları (pytest, ruff)
pip install -r requirements-dev.txt

# Statik analiz ve testler
python -m ruff check .
python -m pytest tests/
```

Testler `tests/conftest.py` üzerinden geçici bir veri klasörü (`FAALIYETTAKIP_HOME`) ve yalıtılmış `QSettings` kullanır; gerçek veritabanına dokunmaz.

```bash
# Windows exe ve Inno Setup kurulum paketi
pip install -r requirements-build.txt
python build_installer.py     # PyInstaller --onedir kararlı exe + SHA-256 özet kapısı + Inno kurulum dosyası

# Yerel sürüm yükseltme aracı (push etmez)
python tools/release.py X.Y.Z
```

Paketleme ve yayın ayrıntıları için `docs/wiki/exe-dagitim-rehberi.md`, `docs/wiki/surum-yayinlama.md` ve `docs/wiki/guncelleme-sistemi.md` dosyalarına bakabilirsiniz.

---

## 📁 Proje Yapısı

Mimari: **QML Views/Modals ↔ Python Bridges ↔ Database Repositories & Services ↔ SQLite / Harici API'ler**

```
P001-Faaliyet_Takip_Programi/
├── main.py                      # PySide6 başlatıcı, QML engine + Bridge enjeksiyonu
├── version.py                   # Sürüm, uygulama adı ve yayın deposu için tek kaynak
├── constants.py                 # Uygulama sabitleri ve varsayılan türler
├── models.py                    # Veri modelleri (Activity, Plan, Folder, ActivityFilter)
├── utils.py                     # Veri/kaynak dizini, Türkçe normalizasyon, tarih yardımcıları
├── exceptions.py                # Uygulama istisna hiyerarşisi
├── logger_setup.py              # Rotasyonlu ve hassas veri maskelemeli loglama
├── diagnostics.py               # Çökme kancaları, faulthandler, Qt mesaj yönlendirme
├── build_exe.py                 # Kararlı PyInstaller --onedir derleme ve özet kapısı
├── build_installer.py           # Inno Setup kurulum dosyası üretimi ve doğrulama
├── build_verify.py              # Paketlenmiş exe doğrulama aracı
│
├── qml/
│   ├── Main.qml                 # Ana pencere kabuğu, Sidebar, kısayollar, Toast, Loader'lar
│   ├── theme/                   # Theme.qml, Icons.qml, qmldir
│   ├── views/                   # ActivityListView, StatsView, PlansView, DiscoverView, CompareView, SettingsView
│   ├── modals/                  # ActivityFormModal, CategoryDetailModal, FolderManageModal,
│   │                            # MediaPreviewModal, PdfExportModal, PlanFormModal,
│   │                            # RandomPickModal, UpdateModal, YearlyGoalModal
│   └── components/              # Sidebar, CompareButterflyChart, CategoryMonthHeatmap,
│                                # CategoryPieChart, TrendLineChart, DatePickerField,
│                                # DiscoverFilterPopover, DiscoverMediaCard, vb.
│
├── bridges/                     # QML ↔ Python köprüleri (Q_PROPERTY / Slot / Signal)
│   ├── activity_bridge.py
│   ├── app_bridge.py
│   ├── compare_bridge.py
│   ├── discover_bridge.py
│   ├── plan_bridge.py
│   ├── settings_bridge.py
│   ├── stats_bridge.py
│   └── update_bridge.py
│
├── database/                    # SQLite veritabanı ve repository katmanı
│   ├── connection.py            # Bağlantı yönetimi, WAL modu, foreign_keys
│   ├── repository.py            # ActivityRepository — CRUD, arama, istatistik sorguları
│   ├── plan_repository.py       # Plan, klasör ve yıllık hedef işlemleri
│   ├── type_repository.py       # Özel faaliyet türleri
│   ├── hidden_repository.py     # Keşfet'te gizlenen öneriler
│   └── discover_cache.py        # Keşfet detay/tohum/vitrin için TTL'li SQLite önbelleği
│
├── services/                    # Harici API ve yardımcı servisler
│   ├── _base_api_service.py     # Ortak HTTP istemcisi (Session, throttle, retry, keyring)
│   ├── _tmdb_service.py         # TMDB Film/Dizi ortak servis katmanı
│   ├── api_service.py           # Keşfet servis yönlendiricisi
│   ├── movie_api_service.py     # TMDB Film
│   ├── series_api_service.py    # TMDB Dizi
│   ├── game_api_service.py      # RAWG Oyun
│   ├── book_api_service.py      # Open Library Kitap
│   ├── recommendation_engine.py # Zevk profili ve vitrin öneri motoru
│   ├── recommendation_config.py # Dönem, tür, onluk yıl ve platform tanımları
│   ├── discover_filters.py      # Keşfet filtre modeli
│   ├── content_filter.py        # +18 içerik süzgeci
│   ├── cover_fetch_service.py   # Otomatik kapak görseli çekme (LRU + dedup)
│   ├── pdf_service.py           # ReportLab PDF rapor üretimi
│   └── update_service.py        # GitHub Releases güncelleme ve SHA-256 doğrulama
│
├── packaging/                   # launcher.py, launcher.sha256, version info, FaaliyetTakip.iss
├── tools/release.py             # Sürüm yükseltme ve etiket aracı
├── docs/wiki/                   # Mimari kararlar, dağıtım rehberleri ve değişiklik günlüğü
├── screenshots/                 # README ekran görüntüleri
├── assets/ icons/ fonts/        # Kapaklar, ikonlar ve yazı tipleri
└── tests/                       # pytest test paketi
```

---

## 🔌 Kullanılan API'ler

| API | Kullanım Alanı | Ücretsiz Limit |
|-----|----------------|----------------|
| **TMDB** | Film ve Dizi verileri, izleme sağlayıcıları, fragmanlar | Günlük ~1000 istek |
| **RAWG** | Oyun verileri, platformlar ve mağaza bağlantıları | Aylık 20.000 istek |
| **Open Library** | Kitap verileri | Anahtarsız, makul kullanım (`User-Agent` ile) |

---

## 🎨 Teknoloji Yığını

| Teknoloji | Kullanım |
|-----------|----------|
| **Python 3.10+** | Ana programlama dili |
| **PySide6 >= 6.7** | QtQuick/QML masaüstü arayüzü |
| **SQLite 3** | Yerel veritabanı (WAL modu) |
| **ReportLab >= 4.4** | PDF rapor oluşturma |
| **Requests >= 2.32** | HTTP istemcisi |
| **keyring >= 25.0** | API anahtarlarının işletim sistemi kasasında saklanması |
| **pytest / ruff** | Test ve statik analiz (`requirements-dev.txt`) |
| **PyInstaller / Inno Setup** | Windows exe ve kurulum paketi (`requirements-build.txt`) |

---

## 📱 Keşfet Detayları

### Kategori Türleri

**🎬 Film Türleri:**
Aksiyon, Macera, Animasyon, Komedi, Suç, Belgesel, Dram, Aile, Fantastik, Tarih, Korku, Müzik, Gizem, Romantik, Bilim Kurgu, TV Filmi, Gerilim, Savaş, Vahşi Batı

**📺 Dizi Türleri:**
Aksiyon & Macera, Animasyon, Komedi, Suç, Belgesel, Dram, Aile, Çocuk, Gizem, Reality, Bilim Kurgu & Fantezi, Pembe Dizi, Savaş & Politik, Vahşi Batı

**🎮 Oyun Türleri:**
Aksiyon, Indie, Macera, RPG, Strateji, Shooter, Casual, Simülasyon, Bulmaca, Arcade, Platform, MMO, Yarış, Spor, Dövüş, Aile, Masa Oyunu, Kart, Eğitici

**🕹️ Oyun Platformları:**
PC, PlayStation 5, PlayStation 4, Xbox Series X/S, Xbox One, Nintendo Switch

**📚 Kitap Türleri:**
Dünya Klasikleri, Gerilim, Romantik, Bilim Kurgu, Fantastik, Korku, Macera, Tarih, Gizem, Polisiye, Genç Yetişkin, Çocuk, Çizgi Roman, Biyografi, Felsefe, Psikoloji, Kişisel Gelişim, Mutfak, Sanat

### Önbellekleme
Vitrin şeritleri, tohum eşlemeleri ve içerik detayları yerel SQLite `discover_cache` tablosunda TTL (yaşam süresi) ile saklanır ve süresi dolan kayıtlar açılışta otomatik temizlenir. Katalog sayfaları ayrıca bellek içinde 10 dakika önbelleklenir; **Yenile** düğmesiyle taze veri çekilebilir.

---

## ⚙️ Yapılandırma, Loglama ve Hata Ayıklama

### Kullanıcı Veri Klasörü
- **Windows:** `%LOCALAPPDATA%\FaaliyetTakip\`
- **Linux / macOS:** `~/.config/FaaliyetTakip/`
- Test ve yalıtılmış çalıştırma için `FAALIYETTAKIP_HOME` ortam değişkeniyle yönlendirilebilir.

Bu klasörde tutulan dosyalar:
- `faaliyetler.db` — SQLite veritabanı (WAL modu)
- `app.log` — Uygulama günlükleri (5 MB × 3 yedek rotasyonlu; API anahtarı ve token değerleri maskelenir)
- `crash_log.txt` — Yakalanmayan istisnalar ve `faulthandler` çökme raporları (2 MB rotasyonlu)
- `updates.json` — Güncelleme denetim tercihleri

### Hata Ayıklama Modu
Ayrıntılı `DEBUG` seviyesi günlükleri için uygulamayı `--debug` bayrağıyla veya `FAALIYETTAKIP_DEBUG=1` ortam değişkeniyle başlatabilirsiniz.

---

## Katkıda Bulunma

1. Bu repoyu fork edin
2. Feature branch oluşturun (`git checkout -b feature/yeni-ozellik`)
3. Değişikliklerinizi commit edin (`git commit -m 'Yeni özellik ekle'`)
4. Branch'inizi push edin (`git push origin feature/yeni-ozellik`)
5. Pull Request açın

---

## Teşekkürler

- [TMDB](https://www.themoviedb.org/) - Film ve dizi verileri için
- [RAWG](https://rawg.io/) - Oyun verileri için
- [Open Library](https://openlibrary.org/) - Kitap verileri için
- [PySide6 (Qt for Python)](https://doc.qt.io/qtforpython/) - GUI framework için

---

## İletişim

Sorularınız veya önerileriniz için issue açabilirsiniz.

---

**⭐ Bu projeyi beğendiyseniz yıldız vermeyi unutmayın!**
