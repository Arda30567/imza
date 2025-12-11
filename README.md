# Dijital İmza ve Rapor Oluşturucu

Bu uygulama, PDF dosyalarına dijital imza atma ve profesyonel raporlar oluşturma işlevleri sunar. Railway platformunda sorunsuz çalışacak şekilde tasarlanmıştır.

## Özellikler

### PDF İmzalama
- PDF dosyası yükleme ve önizleme
- Canvas üzerinde imza çizimi
- İmza fotoğrafı yükleme ve arka plan temizleme
- İmzanın PDF üzerinde sürükle-bırak konumlandırması
- Çok sayfalı PDF desteği

### Rapor Oluşturma
- Firma ve alıcı bilgileri girişi
- Dinamik ürün/hizmet listesi ekleme
- Otomatik toplam hesaplama
- Profesyonel PDF rapor formatı
- Türkçe karakter desteği

## Gereksinimler

- Python 3.10 veya üzeri
- Railway hesabı (deploy için)

## Kurulum

### 1. Font Dosyasını İndirme

Uygulama Türkçe karakter desteği için DejaVu Sans fontunu kullanır. Font dosyasını indirmek için:

```bash
# static/fonts klasörüne gidin
cd static/fonts

# DejaVu Sans fontunu indirin
wget https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans.ttf

# Veya alternatif olarak
curl -O https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans.ttf
```

### 2. Yerel Geliştirme

```bash
# Gerekli paketleri yükleyin
pip install -r requirements.txt

# Uygulamayı başlatın
python app.py
```

Uygulama `http://localhost:5000` adresinde çalışacaktır.

## Railway'e Deploy

### 1. GitHub'a Push

```bash
# Git deposu başlatın
git init
git add .
git commit -m "Initial commit"

# GitHub'a pushlayın (GitHub hesabınızda yeni repo oluşturun)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
git push -u origin main
```

### 2. Railway'de Deploy

1. [Railway](https://railway.app) hesabınıza giriş yapın
2. "New Project" butonuna tıklayın
3. "Deploy from GitHub" seçin
4. GitHub hesabınızı bağlayın ve proje deposunu seçin
5. Railway otomatik olarak deploy edecektir

### 3. Ortam Değişkenleri

Railway otomatik olarak PORT değişkenini ayarlar. Ekstra konfigürasyon gerekmez.

## Kullanım

### PDF İmzalama

1. "PDF İmzalama" sekmesini seçin
2. PDF dosyası yükleyin
3. İmza yöntemini seçin (çizim veya fotoğraf)
4. İmzanızı oluşturun veya yükleyin
5. İmzanın konumunu ayarlayın
6. "PDF İmzala ve İndir" butonuna tıklayın

### Rapor Oluşturma

1. "Rapor Oluştur" sekmesini seçin
2. Firma ve alıcı bilgilerini doldurun
3. Ürün/hizmetleri ekleyin
4. Otomatik hesaplanan toplamı kontrol edin
5. "Rapor Oluştur ve İndir" butonuna tıklayın

## Teknik Detaylar

### Kütüphaneler

- **Flask**: Web framework
- **reportlab**: PDF oluşturma
- **pypdf**: PDF manipülasyonu
- **Pillow**: Görüntü işleme
- **numpy**: Sayısal hesaplama
- **scipy**: Bilimsel hesaplama (morfolojik işlemler için)

### Güvenlik

- Dosya yükleme uzantı kontrolü
- Maksimum dosya boyutu: 20MB
- Güvenli dosya adı kullanımı (secure_filename)

### Performans

- Memory-based PDF işleme (dosya sistemi kullanmaz)
- İmza görüntüleri optimize edilir
- Otomatik arka plan temizleme

## Sorun Giderme

### Font Hatası
Eğer font dosyası bulunamazsa, raporlar varsayılan font ile oluşturulur. Türkçe karakterler düzgün görünmeyebilir.

### Bellek Hatası
Büyük PDF dosyaları için Railway'in free tier sınırlamaları yetersiz olabilir. Daha büyük dosyalar için ücretli plan gerekebilir.

### İmza Görünmüyor
İmza konumunu kontrol edin ve PDF sayfasının doğru seçildiğinden emin olun.

## Lisans

Bu proje MIT lisansı altında lisanslanmıştır.# imza
