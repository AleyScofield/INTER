# Smart Shelf CEN-1

Flask API ve stok paneli. İlk entegrasyon SQLite ve tek SKU kullanır.

## Başlatma

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Panel [127.0.0.1:5001](http://127.0.0.1:5001/), durum kontrolü [127.0.0.1:5001/health](http://127.0.0.1:5001/health). ESP8266 aynı yerel ağdayken firmware'de API_URL değerini Mac'in yerel IP adresini kullanarak `http://<MAC_LAN_IP>:5001/api/v1/events` biçiminde ayarlayın. Sunucu 5001 portunda, debug kapalı çalışır. Port kullanımdaysa önce aynı porttaki eski backend oturumunu kapatın. Entegrasyon için güvenilir bir yerel ağ kullanın.

SQLite dosyası varsayılan olarak `instance/smart_shelf.db` konumunda oluşur. Önceki starter SQLite dosyası kullanılırsa başlangıçta cihaz zamanının boş kalabilmesi için şema güncellenir. Mevcut ürün, stok ve olay kayıtları korunur. Ayrı bir demo veritabanı için `DATABASE_URL=sqlite:///demo.db python run.py` ile başlatın.

## CEN-2 olay sözleşmesi

`POST /api/v1/events` JSON nesnesi alır. Zorunlu alanlar `device_id`, `event_id`, `boot_id`, `seq`, `t_ms`, `delta_weight_g`, `delta_count` ve `status`. `product_id` gönderilmez. `device_ts` eksik, boş veya null olabilir. Saat dilimli ISO-8601 değerleri UTC'ye çevrilir. `t_ms` cihazın açılışından beri geçen milisaniyedir. İlk test yalnızca olay ucunu kullanır, heartbeat gerekmez.

| İstek | HTTP | Stok etkisi |
| --- | --- | --- |
| Yeni normal | 201 | `delta_count` eklenir |
| Yeni uncertain | 201 | Olay kaydedilir ve stok aynı kalır |
| Aynı event_id yeniden gönderilir | 200 | Yeni satır veya stok hareketi oluşmaz |
| Aynı cihaz, açılış ve sıra ile farklı event_id | 409 | Veri yazılmaz |
| Geçersiz JSON veya alan | 400 | Veri yazılmaz |

## Entegrasyon testi

Temiz bir demo veritabanı ile paneli açın. Aşağıdaki sıra normal, uncertain ve duplicate davranışını gösterir. Beklenen sonuç 1 adet stok ve 2 olay satırıdır.

```sh
python integration_smoke.py
python -m pytest -q
```

Smoke testi benzersiz kimlikler kullanır ve çalıştığı veritabanına iki sentetik olay ekler. Tekrarlanırsa stok her çalıştırmada bir adet artar. Alper aynı üç isteği firmware'in ürettiği JSON'larla çalıştırabilir. Rapor #5 için panel ve HTTP sonuçlarını kaydedin.
