CREATE TABLE devices (
	device_id VARCHAR(80) NOT NULL, 
	last_seen_at DATETIME, 
	PRIMARY KEY (device_id)
);
CREATE TABLE products (
	product_id INTEGER NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	unit_weight_g FLOAT NOT NULL, 
	current_stock INTEGER NOT NULL, 
	PRIMARY KEY (product_id)
);
CREATE TABLE stock_events (
	id INTEGER NOT NULL, 
	device_id VARCHAR(80) NOT NULL, 
	event_id VARCHAR(160) NOT NULL, 
	boot_id VARCHAR(80) NOT NULL, 
	seq BIGINT NOT NULL, 
	device_ts VARCHAR(64), 
	t_ms BIGINT NOT NULL, 
	delta_weight_g FLOAT NOT NULL, 
	delta_count INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	applied_to_stock BOOLEAN NOT NULL, 
	received_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_device_boot_seq UNIQUE (device_id, boot_id, seq), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id)
);
CREATE UNIQUE INDEX ix_stock_events_event_id ON stock_events (event_id);
