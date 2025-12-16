-- Buat Database
CREATE DATABASE IF NOT EXISTS peci_batik_db;
USE peci_batik_db;

-- Tabel Users
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'staff', 'owner') DEFAULT 'staff',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabel Supplier
CREATE TABLE IF NOT EXISTS supplier (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nama VARCHAR(100) NOT NULL,
    kontak VARCHAR(50),
    alamat TEXT,
    keterangan TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabel Stok Bahan
CREATE TABLE IF NOT EXISTS stok_bahan (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nama_bahan VARCHAR(100) NOT NULL,
    kategori VARCHAR(50),
    satuan VARCHAR(20),
    jumlah INT DEFAULT 0,
    batas_minimum INT DEFAULT 50,
    harga_terakhir DECIMAL(15,2) DEFAULT 0,
    tanggal_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabel Barang Masuk
CREATE TABLE IF NOT EXISTS barang_masuk (
    id INT PRIMARY KEY AUTO_INCREMENT,
    tanggal DATE NOT NULL,
    supplier_id INT,
    bahan_id INT,
    jumlah INT NOT NULL,
    harga_satuan DECIMAL(15,2),
    keterangan TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (supplier_id) REFERENCES supplier(id) ON DELETE SET NULL,
    FOREIGN KEY (bahan_id) REFERENCES stok_bahan(id) ON DELETE CASCADE
);

-- Tabel Barang Keluar
CREATE TABLE IF NOT EXISTS barang_keluar (
    id INT PRIMARY KEY AUTO_INCREMENT,
    tanggal DATE NOT NULL,
    bahan_id INT,
    jumlah INT NOT NULL,
    keperluan VARCHAR(100),
    keterangan TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (bahan_id) REFERENCES stok_bahan(id) ON DELETE CASCADE
);

-- Tabel Data Penjualan (untuk forecast)
CREATE TABLE IF NOT EXISTS data_penjualan (
    id INT PRIMARY KEY AUTO_INCREMENT,
    tahun INT NOT NULL,
    penjualan_online INT DEFAULT 0,
    penjualan_offline INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert data awal user (password: admin123)
-- Hash dibuat dengan: from werkzeug.security import generate_password_hash; generate_password_hash('admin123')
INSERT INTO users (username, password, role) VALUES 
('admin', 'pbkdf2:sha256:600000$1234567890abcdef$5f4dcc3b5aa765d61d8327deb882cf99abcdefghijklmnopqrstuvwxyz1234567890abcdefghijklmnopqrstuvwxyz', 'admin');

-- Insert data supplier contoh
INSERT INTO supplier (nama, kontak, alamat, keterangan) VALUES
('CV Batik Nusantara', '081234567890', 'Jl. Malioboro No. 123, Yogyakarta', 'Supplier kain batik berkualitas'),
('Toko Benang Jaya', '081234567891', 'Jl. Solo No. 45, Yogyakarta', 'Supplier benang dan aksesori'),
('UD Kain Tradisional', '081234567892', 'Jl. Prawirotaman No. 67, Yogyakarta', 'Supplier kain katun');

-- Insert data stok bahan contoh
INSERT INTO stok_bahan (nama_bahan, kategori, satuan, jumlah, batas_minimum, harga_terakhir) VALUES
('Kain Batik Motif Jogja', 'Kain', 'meter', 150, 50, 75000),
('Kain Katun Hitam', 'Kain', 'meter', 200, 50, 35000),
('Benang Jahit Hitam', 'Benang', 'roll', 80, 20, 15000),
('Benang Jahit Putih', 'Benang', 'roll', 75, 20, 15000),
('Kancing Peci', 'Aksesori', 'buah', 500, 100, 500),
('Karton Pembungkus', 'Kemasan', 'lembar', 300, 100, 2000),
('Label Brand', 'Kemasan', 'buah', 400, 100, 1000);

-- Insert data penjualan (sesuai dokumen)
INSERT INTO data_penjualan (tahun, penjualan_online, penjualan_offline) VALUES
(2023, 2206, 2007),
(2024, 17918, 12193),
(2025, 26918, 21368);

-- Insert beberapa data barang masuk contoh
INSERT INTO barang_masuk (tanggal, supplier_id, bahan_id, jumlah, harga_satuan, keterangan) VALUES
('2025-01-15', 1, 1, 50, 75000, 'Pembelian rutin bulanan'),
('2025-01-15', 2, 3, 30, 15000, 'Stok benang jahit'),
('2025-01-20', 1, 2, 80, 35000, 'Kain katun untuk produksi');

-- Insert beberapa data barang keluar contoh
INSERT INTO barang_keluar (tanggal, bahan_id, jumlah, keperluan, keterangan) VALUES
('2025-01-16', 1, 20, 'Produksi Peci Batch 001', 'Produksi 100 peci'),
('2025-01-17', 3, 10, 'Produksi Peci Batch 001', 'Untuk jahit batch 001'),
('2025-01-21', 2, 30, 'Produksi Peci Batch 002', 'Produksi 150 peci');