# Smart Shelf · CEN‑1 veritabanı

Songül, bu pakette Flask-SQLAlchemy model dosyası, SQLite şeması ve iki sentetik olay içeren örnek veritabanı var. Örnekte bir normal olay, bir uncertain olay ve normal olayın tekrar gönderimi kullanıldı. Veritabanında iki olay satırı ve bir adet stok var.

| Konu | Uygulama |
| --- | --- |
| Ürün | `products.product_id = 1` sunucudaki tek SKU. Kimlik tamsayıdır ve cihazın JSON verisinde bulunmaz. Geçici 50 g birim kütlesi `products.unit_weight_g` alanındadır. |
| Mevcut stok | `products.current_stock` saklanan stok değeridir. Ayrı stok tablosu yok. Yeni bir `normal` olayın `delta_count` değeri bu alana eklenir. `uncertain` ve tekrarlar stoğu değiştirmez. |
| Olay geçmişi | `stock_events.device_id`, `devices.device_id` alanına bağlıdır. `event_id` benzersizdir. Cihaz, açılış kimliği ve sıra numarasının birleşimi de benzersizdir. `applied_to_stock` olayın stoğa işlenip işlenmediğini gösterir. Olay tablosunda ürün kimliği yoktur. |
| Zaman | `device_ts` cihazın UTC zamanı ve boş kalabilir. `received_at` sunucunun UTC kayıt zamanıdır. SQLite bu alanın UTC değerini saat dilimi eki olmadan saklar. API çıktısı UTC ekini içerir. `t_ms` açılıştan beri geçen milisaniyedir. |
| Düşük stok | İlk entegrasyonda uyarı tablosu ve otomatik uyarı yok. Analiz tarafı kendi belirlediği eşikle `products.current_stock` alanını sorgulayabilir. |
| Hedef veritabanı | İlk ortak test SQLite ile. Backend'de MySQL bağlantı seçeneği mevcut. Geçiş tarihi belirlenmedi ve bu teslimde MySQL üzerinde doğrulama yapılmadı. |
| Analiz tabloları | Ortak SQLite dosyasına ayrı adlarla, örneğin `ien_*` ön ekiyle, eklenebilir. Geliştirme sırasında örnek dosyanın kopyasını kullanabilir, Text-to-SQL sorgularını salt okunur bağlantıyla çalıştırabilirsin. |

```sql
SELECT product_id, name, unit_weight_g, current_stock
FROM products
ORDER BY product_id;

SELECT device_id, event_id, device_ts, received_at, t_ms,
       delta_count, status, applied_to_stock
FROM stock_events
ORDER BY id DESC;
```

Olaylardan stok hareketini hesaplamak gerekirse yalnızca `applied_to_stock = 1` satırlarını topla. Başlangıç stoku ayrıca hesaba katılır. Güncel stok soruları için doğrudan `products.current_stock` alanını kullan.


## IEN entegrasyonu ve Text-to-SQL denemesi

[IEN analiz deposu](https://github.com/songulyuksel/interdiciplinary_project), M5 ürünleri için CSV tabanlı EOQ, ROP ve Monte Carlo çalışmasını içerir. M5 `item_id` değerleri ile canlı rafın `product_id = 1` kaydı arasında eşleme tanımlanmamıştır. Simülasyonda envanter pozisyonu, eldeki stok ile yoldaki siparişlerin toplamıdır. CEN-1 `current_stock` alanı eldeki raf stoğunu gösterir.

“Bu ürünün raf stoğu 3 adedin altında mı?” sorusunu [sentetik SQLite dosyası](smart_shelf_example.db) ile denemek için:

```sql
SELECT product_id, current_stock, current_stock < 3 AS low_stock
FROM products
WHERE product_id = 1;
```

Örnek dosyada sonuç `product_id = 1`, `current_stock = 1`, `low_stock = 1` olur. Buradaki 3 adet yalnızca sorgu örneğinin eşiğidir.
