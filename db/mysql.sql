-- NammaBuild Mart | MySQL 8 / MariaDB 10.4+ (XAMPP)
CREATE DATABASE IF NOT EXISTS nammabuild_mart CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE nammabuild_mart;
CREATE TABLE IF NOT EXISTS users (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(100) NOT NULL, email VARCHAR(190) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL, role ENUM('customer','supplier','admin') NOT NULL,
 phone VARCHAR(25) NOT NULL DEFAULT '', status ENUM('active','pending','rejected','suspended','blocked') NOT NULL,
 rejection_reason VARCHAR(500) DEFAULT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS supplier_profiles (
 user_id INT UNSIGNED PRIMARY KEY, shop_name VARCHAR(120) NOT NULL, location VARCHAR(120) NOT NULL,
 address VARCHAR(255) NOT NULL DEFAULT '', description VARCHAR(500) NOT NULL DEFAULT '',
 FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS addresses (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, user_id INT UNSIGNED NOT NULL,
 label VARCHAR(60) NOT NULL, recipient VARCHAR(100) NOT NULL, phone VARCHAR(25) NOT NULL,
 address VARCHAR(255) NOT NULL, city VARCHAR(120) NOT NULL, pincode VARCHAR(10) NOT NULL,
 FOREIGN KEY(user_id) REFERENCES users(id), INDEX(user_id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS categories (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL UNIQUE, name_kn VARCHAR(150) NOT NULL DEFAULT '',
 icon VARCHAR(20) NOT NULL DEFAULT '▦', active TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS materials (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, category_id INT UNSIGNED NOT NULL,
 name VARCHAR(150) NOT NULL, name_kn VARCHAR(150) NOT NULL DEFAULT '', brand VARCHAR(100) NOT NULL,
 unit VARCHAR(60) NOT NULL, specifications VARCHAR(1000) NOT NULL, active TINYINT(1) NOT NULL DEFAULT 1,
 FOREIGN KEY(category_id) REFERENCES categories(id), UNIQUE(category_id,name,brand,unit)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS products (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, supplier_id INT UNSIGNED NOT NULL, material_id INT UNSIGNED NOT NULL,
 price DECIMAL(12,2) NOT NULL, delivery_charge DECIMAL(12,2) NOT NULL DEFAULT 0, stock INT UNSIGNED NOT NULL DEFAULT 0,
 image VARCHAR(190) DEFAULT NULL, description VARCHAR(1000) NOT NULL DEFAULT '', active TINYINT(1) NOT NULL DEFAULT 1, moderated TINYINT(1) NOT NULL DEFAULT 0,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(supplier_id) REFERENCES users(id), FOREIGN KEY(material_id) REFERENCES materials(id),
 UNIQUE(supplier_id,material_id), INDEX(material_id,active), CHECK(price > 0), CHECK(delivery_charge >= 0)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS orders (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, customer_id INT UNSIGNED NOT NULL, supplier_id INT UNSIGNED NOT NULL,
 fulfillment ENUM('delivery','pickup') NOT NULL, payment_method ENUM('cod','demo_online') NOT NULL,
 payment_status ENUM('pending','simulated_paid','paid_on_completion','simulated_refunded','not_collected') NOT NULL,
 status ENUM('placed','confirmed','preparing','ready_dispatch','out_for_delivery','otp_verified','delivered','cancelled','rejected') NOT NULL DEFAULT 'placed',
 address_snapshot VARCHAR(600) NOT NULL, subtotal DECIMAL(14,2) NOT NULL, delivery_total DECIMAL(14,2) NOT NULL,
 total DECIMAL(14,2) NOT NULL, cancellation_reason VARCHAR(500) DEFAULT NULL,
 otp_nonce CHAR(32) DEFAULT NULL, otp_version INT UNSIGNED NOT NULL DEFAULT 0,
 otp_expires_at DATETIME DEFAULT NULL, otp_attempts INT UNSIGNED NOT NULL DEFAULT 0, otp_verified_at DATETIME DEFAULT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 FOREIGN KEY(customer_id) REFERENCES users(id), FOREIGN KEY(supplier_id) REFERENCES users(id),
 INDEX(customer_id,created_at), INDEX(supplier_id,status)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS order_items (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, order_id INT UNSIGNED NOT NULL, product_id INT UNSIGNED NOT NULL,
 material_name VARCHAR(150) NOT NULL, brand VARCHAR(100) NOT NULL, unit VARCHAR(60) NOT NULL,
 quantity INT UNSIGNED NOT NULL, price DECIMAL(12,2) NOT NULL, delivery_charge DECIMAL(12,2) NOT NULL,
 FOREIGN KEY(order_id) REFERENCES orders(id), FOREIGN KEY(product_id) REFERENCES products(id), CHECK(quantity > 0)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS order_events (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, order_id INT UNSIGNED NOT NULL, status VARCHAR(40) NOT NULL,
 actor_id INT UNSIGNED NOT NULL, note VARCHAR(500) NOT NULL DEFAULT '', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(order_id) REFERENCES orders(id), FOREIGN KEY(actor_id) REFERENCES users(id), INDEX(order_id,id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS reviews (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, order_id INT UNSIGNED NOT NULL UNIQUE,
 order_item_id INT UNSIGNED NOT NULL, customer_id INT UNSIGNED NOT NULL, product_id INT UNSIGNED NOT NULL,
 supplier_id INT UNSIGNED NOT NULL, product_rating TINYINT UNSIGNED NOT NULL, supplier_rating TINYINT UNSIGNED NOT NULL,
 comment VARCHAR(1000) NOT NULL, visible TINYINT(1) NOT NULL DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(order_id) REFERENCES orders(id), FOREIGN KEY(order_item_id) REFERENCES order_items(id),
 FOREIGN KEY(customer_id) REFERENCES users(id), FOREIGN KEY(product_id) REFERENCES products(id),
 FOREIGN KEY(supplier_id) REFERENCES users(id), CHECK(product_rating BETWEEN 1 AND 5), CHECK(supplier_rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS notifications (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, user_id INT UNSIGNED NOT NULL,
 title VARCHAR(150) NOT NULL, message VARCHAR(500) NOT NULL, is_read TINYINT(1) NOT NULL DEFAULT 0,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(user_id) REFERENCES users(id), INDEX(user_id,is_read)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS password_resets (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, user_id INT UNSIGNED NOT NULL, token_hash VARCHAR(255) NOT NULL,
 expires_at DATETIME NOT NULL, attempts INT UNSIGNED NOT NULL DEFAULT 0, used_at DATETIME DEFAULT NULL,
 FOREIGN KEY(user_id) REFERENCES users(id), INDEX(user_id,id)
) ENGINE=InnoDB;
INSERT IGNORE INTO categories(name,name_kn,icon) VALUES
 ('Cement','ಸಿಮೆಂಟ್','◉'),('Steel','ಉಕ್ಕು','▥'),('Bricks & Blocks','ಇಟ್ಟಿಗೆ ಮತ್ತು ಬ್ಲಾಕ್‌ಗಳು','▦'),
 ('Sand & Aggregates','ಮರಳು ಮತ್ತು ಜಲ್ಲಿ','◈'),('Plumbing','ಪ್ಲಂಬಿಂಗ್','◒'),('Paint & Finishes','ಬಣ್ಣಗಳು','◐');
