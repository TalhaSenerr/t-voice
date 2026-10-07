# T-Voice

Windows için Türkçe ve İngilizce konuşmayı cihaz üzerinde yazıya çeviren masaüstü uygulaması.

## Özellikler

- Konuşmayı yerel Whisper modelleriyle çözümler; ses ve metin geçmişini uygulama olarak saklamaz.
- Sonucu kopyalar, metin dosyasına kaydeder veya istenirse etkin yazı alanına yazar.
- Her Windows kullanıcısı **Ayarlar → Bas konuş kısayolu** alanına tıklayıp istediği kısayolu seçebilir. F10 varsayılandır. Düğmeye tıklayıp istediğin tuşa basman yeterli: harf, rakam, F1–F24, noktalama (Ş, Ç, Ö…), sayısal tuş takımı, Pause/ScrollLock ve medya tuşları, tek başına ya da Ctrl, Alt, Shift, Windows ile birleşik. Tek başına yazı tuşu seçersen (ör. `A`) Ayarlar uyarır: o tuş T-Voice açıkken diğer uygulamalarda çalışmaz. Ctrl/Alt/Shift/Windows tuşları tek başına atanamaz (bunun için klavye kancası gerekir; uygulama bilerek kanca kullanmaz).
- Açık ve koyu tema: **Ayarlar → Görünüm** ya da kenar çubuğundaki düğmeyle Sistem / Açık / Koyu seçilir; Sistem, Windows'un ayarını izler.
- Boştayken belleği Windows'a geri verir: Turbo modeli hazır beklerken Görev Yöneticisi'nde birkaç MB görünür.
- Tercihler Windows hesabına bağlı DPAPI korumasıyla yerel olarak saklanır. Kısayol ayarı depoya gönderilmez; arkadaşlarınız kendi kısayollarını belirler.

## Kaynaktan çalıştırma

Windows ve Python 3.12 gerekir. PowerShell'de:

```powershell
.\Kurulum.ps1
.\Baslat.cmd
```

Uygulama hazır paket olarak `dist\T-Voice` altında oluşturulabilir:

```powershell
.\Derle.ps1
```

İlk kurulum ve model indirme adımları için [README.txt](README.txt), kullanım ve gizlilik için [KULLANIM.html](KULLANIM.html) dosyasına bakın. Üçüncü taraf bağımlılıkların lisansları [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt) ve `licenses/` klasöründedir.
