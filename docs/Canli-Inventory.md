# Ortak inventory ve Text-to-SQL

[Ortak demo veritabanı](smart_shelf_ortak_demo.db) 1 adet stok ve iki sentetik raf
olayı içerir. Songül'ün M5 analizleri, EOQ/ROP ve Monte Carlo sonuçları aynı
dosyada sorgulanabilir.

## Canlı veritabanını hazırlama

Önce [CEN-1 kurulumunu](../README.md) tamamlayın. Proje klasöründe sanal ortam
açıkken bir kez çalıştırın:

```sh
python import_ien.py
python run.py
```

İçe aktarma, varsayılan `instance/smart_shelf.db` dosyasına IEN tablolarını
ve görünümlerini ekler. Mevcut raf stok ve olay kayıtları korunur. Demo
dosyasındaki iki sentetik olay canlı veritabanına kopyalanmaz. Canlı kurulumda
başka bir SQLite dosyası kullanılıyorsa `--target` ile onun yolunu verin ve
Flask'ı aynı dosyayı gösteren `DATABASE_URL` ile başlatın.

Text-to-SQL'i Flask ile aynı makinede çalıştırın ve aynı SQLite dosyasını
salt okunur açın. Python'da mutlak yol ile `sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)`
kullanılabilir. Songül'ün farklı bir makinede çalıştığı ilk deneme için
ortak demo dosyası kullanılabilir.

| Soru | Kaynak |
| --- | --- |
| Rafta kaç adet var? | `v_raf_stogu.on_hand_units` |
| Hangi olay stoğa işlendi? | `v_raf_olaylari.applied_to_stock` |
| M5 ürünü için sipariş noktası nedir? | `v_item_scenario_overview.rop_units` |

Canlı rafın `product_id` alanı ile M5'in `item_id` alanı arasında eşleme
tanımlı değildir. ROP ve EOQ değerleri M5 senaryolarına aittir.
