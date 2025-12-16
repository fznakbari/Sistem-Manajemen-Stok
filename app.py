from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import pymysql
import json
import os
from functools import wraps

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = 'your-secret-key-here-change-this'

def get_db_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='', 
        database='peci_batik_db',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )

# Decorator untuk halaman yang memerlukan login
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Silakan login terlebih dahulu', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== ROUTES AUTHENTICATION ====================

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = %s", [username])
        user = cur.fetchone()
        cur.close()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash('Login berhasil!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Username atau password salah', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        role = request.form.get('role', 'staff')
        
        if password != confirm_password:
            flash('Password tidak cocok', 'danger')
            return redirect(url_for('register'))
        
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = %s", [username])
        existing_user = cur.fetchone()
        
        if existing_user:
            flash('Username sudah digunakan', 'danger')
            cur.close()
            conn.close()
            return redirect(url_for('register'))
        
        hashed_password = generate_password_hash(password)
        cur.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)", 
                   (username, hashed_password, role))
        conn.commit()
        cur.close()
        conn.close()
        
        flash('Registrasi berhasil! Silakan login', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah logout', 'info')
    return redirect(url_for('login'))

# ==================== ROUTES DASHBOARD ====================

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Total stok bahan
    cur.execute("SELECT SUM(jumlah) as total FROM stok_bahan")
    total_stok = cur.fetchone()['total'] or 0
    
    # Barang masuk hari ini
    cur.execute("""
        SELECT COUNT(*) as total FROM barang_masuk 
        WHERE DATE(tanggal) = CURDATE()
    """)
    barang_masuk_hari_ini = cur.fetchone()['total']
    
    # Barang keluar hari ini
    cur.execute("""
        SELECT COUNT(*) as total FROM barang_keluar 
        WHERE DATE(tanggal) = CURDATE()
    """)
    barang_keluar_hari_ini = cur.fetchone()['total']
    
    # Stok menipis (dibawah batas minimum)
    cur.execute("""
        SELECT COUNT(*) as total FROM stok_bahan 
        WHERE jumlah < batas_minimum
    """)
    stok_menipis = cur.fetchone()['total']
    
    # Data untuk grafik pergerakan stok 7 hari terakhir
    cur.execute("""
        SELECT 
            DATE(tanggal) as tanggal,
            SUM(CASE WHEN tipe = 'Masuk' THEN jumlah ELSE 0 END) as total_masuk,
            SUM(CASE WHEN tipe = 'Keluar' THEN jumlah ELSE 0 END) as total_keluar
        FROM (
            SELECT tanggal, jumlah, 'Masuk' as tipe FROM barang_masuk 
            WHERE tanggal >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            UNION ALL
            SELECT tanggal, jumlah, 'Keluar' as tipe FROM barang_keluar 
            WHERE tanggal >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        ) as transaksi
        GROUP BY DATE(tanggal)
        ORDER BY tanggal
    """)
    data_pergerakan = cur.fetchall()
    
    # Stok bahan yang menipis
    cur.execute("""
        SELECT * FROM stok_bahan 
        WHERE jumlah < batas_minimum 
        ORDER BY jumlah ASC 
        LIMIT 5
    """)
    stok_rendah = cur.fetchall()
    
    cur.close()
    conn.close()
    
    return render_template('dashboard.html',
                         total_stok=total_stok,
                         barang_masuk_hari_ini=barang_masuk_hari_ini,
                         barang_keluar_hari_ini=barang_keluar_hari_ini,
                         stok_menipis=stok_menipis,
                         data_pergerakan=data_pergerakan,
                         stok_rendah=stok_rendah)

# ==================== ROUTES BARANG MASUK ====================

@app.route('/barang-masuk')
@login_required
def barang_masuk():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT bm.*, s.nama as supplier_nama 
        FROM barang_masuk bm
        LEFT JOIN supplier s ON bm.supplier_id = s.id
        ORDER BY bm.tanggal DESC
    """)
    barang_masuk = cur.fetchall()
    
    cur.execute("SELECT * FROM supplier ORDER BY nama")
    suppliers = cur.fetchall()
    
    cur.execute("SELECT * FROM stok_bahan ORDER BY nama_bahan")
    bahan = cur.fetchall()
    
    cur.close()
    conn.close()
    
    return render_template('barang_masuk.html', 
                         barang_masuk=barang_masuk,
                         suppliers=suppliers,
                         bahan=bahan,
                         now=datetime.now())

@app.route('/barang-masuk/tambah', methods=['POST'])
@login_required
def tambah_barang_masuk():
    tanggal = request.form['tanggal']
    supplier_id = request.form['supplier_id']
    bahan_id = request.form['bahan_id']
    jumlah = int(request.form['jumlah'])
    harga_satuan = float(request.form['harga_satuan'])
    keterangan = request.form.get('keterangan', '')
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Insert barang masuk
    cur.execute("""
        INSERT INTO barang_masuk (tanggal, supplier_id, bahan_id, jumlah, harga_satuan, keterangan)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (tanggal, supplier_id, bahan_id, jumlah, harga_satuan, keterangan))
    
    # Update stok
    cur.execute("""
        UPDATE stok_bahan 
        SET jumlah = jumlah + %s, 
            harga_terakhir = %s,
            tanggal_update = NOW()
        WHERE id = %s
    """, (jumlah, harga_satuan, bahan_id))
    
    conn.commit()
    cur.close()
    conn.close()
    
    flash('Barang masuk berhasil ditambahkan', 'success')
    return redirect(url_for('barang_masuk'))

# ==================== ROUTES BARANG KELUAR ====================

@app.route('/barang-keluar')
@login_required
def barang_keluar():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT bk.*, sb.nama_bahan, sb.satuan
        FROM barang_keluar bk
        LEFT JOIN stok_bahan sb ON bk.bahan_id = sb.id
        ORDER BY bk.tanggal DESC
    """)
    barang_keluar = cur.fetchall()
    
    cur.execute("SELECT * FROM stok_bahan WHERE jumlah > 0 ORDER BY nama_bahan")
    bahan = cur.fetchall()
    
    cur.close()
    conn.close()
    
    return render_template('barang_keluar.html', 
                         barang_keluar=barang_keluar,
                         bahan=bahan)

@app.route('/barang-keluar/tambah', methods=['POST'])
@login_required
def tambah_barang_keluar():
    tanggal = request.form['tanggal']
    bahan_id = request.form['bahan_id']
    jumlah = int(request.form['jumlah'])
    keperluan = request.form['keperluan']
    keterangan = request.form.get('keterangan', '')
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Cek stok tersedia
    cur.execute("SELECT jumlah FROM stok_bahan WHERE id = %s", [bahan_id])
    stok = cur.fetchone()
    
    if not stok or stok['jumlah'] < jumlah:
        flash('Stok tidak mencukupi', 'danger')
        cur.close()
        conn.close()
        return redirect(url_for('barang_keluar'))
    
    # Insert barang keluar
    cur.execute("""
        INSERT INTO barang_keluar (tanggal, bahan_id, jumlah, keperluan, keterangan)
        VALUES (%s, %s, %s, %s, %s)
    """, (tanggal, bahan_id, jumlah, keperluan, keterangan))
    
    # Update stok
    cur.execute("""
        UPDATE stok_bahan 
        SET jumlah = jumlah - %s,
            tanggal_update = NOW()
        WHERE id = %s
    """, (jumlah, bahan_id))
    
    conn.commit()
    cur.close()
    conn.close()
    
    flash('Barang keluar berhasil ditambahkan', 'success')
    return redirect(url_for('barang_keluar'))

# ==================== ROUTES STOK BAHAN ====================

@app.route('/stok-bahan')
@login_required
def stok_bahan():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM stok_bahan ORDER BY nama_bahan")
    stok = cur.fetchall()
    cur.close()
    conn.close()
    
    return render_template('stok_bahan.html', stok=stok)

@app.route('/stok-bahan/tambah', methods=['POST'])
@login_required
def tambah_stok_bahan():
    nama_bahan = request.form['nama_bahan']
    kategori = request.form['kategori']
    satuan = request.form['satuan']
    jumlah = int(request.form['jumlah'])
    batas_minimum = int(request.form['batas_minimum'])
    harga_terakhir = float(request.form.get('harga_terakhir', 0))
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO stok_bahan (nama_bahan, kategori, satuan, jumlah, batas_minimum, harga_terakhir)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (nama_bahan, kategori, satuan, jumlah, batas_minimum, harga_terakhir))
    conn.commit()
    cur.close()
    conn.close()
    
    flash('Stok bahan berhasil ditambahkan', 'success')
    return redirect(url_for('stok_bahan'))

@app.route('/stok-bahan/edit/<int:id>', methods=['POST'])
@login_required
def edit_stok_bahan(id):
    nama_bahan = request.form['nama_bahan']
    kategori = request.form['kategori']
    satuan = request.form['satuan']
    jumlah = int(request.form['jumlah'])
    batas_minimum = int(request.form['batas_minimum'])
    harga_terakhir = float(request.form.get('harga_terakhir', 0))
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE stok_bahan 
        SET nama_bahan = %s, kategori = %s, satuan = %s, 
            jumlah = %s, batas_minimum = %s, harga_terakhir = %s,
            tanggal_update = NOW()
        WHERE id = %s
    """, (nama_bahan, kategori, satuan, jumlah, batas_minimum, harga_terakhir, id))
    conn.commit()
    cur.close()
    conn.close()
    
    flash('Stok bahan berhasil diupdate', 'success')
    return redirect(url_for('stok_bahan'))

# ==================== ROUTES SUPPLIER ====================

@app.route('/supplier')
@login_required
def supplier():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM supplier ORDER BY nama")
    suppliers = cur.fetchall()
    cur.close()
    conn.close()
    
    return render_template('supplier.html', suppliers=suppliers)

@app.route('/supplier/tambah', methods=['POST'])
@login_required
def tambah_supplier():
    nama = request.form['nama']
    kontak = request.form['kontak']
    alamat = request.form['alamat']
    keterangan = request.form.get('keterangan', '')
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO supplier (nama, kontak, alamat, keterangan)
        VALUES (%s, %s, %s, %s)
    """, (nama, kontak, alamat, keterangan))
    conn.commit()
    cur.close()
    conn.close()
    
    flash('Supplier berhasil ditambahkan', 'success')
    return redirect(url_for('supplier'))

# ==================== ROUTES LAPORAN ====================

@app.route('/laporan')
@login_required
def laporan():
    conn = get_db_connection()
    cur = conn.cursor()
    
    # FORECAST MENGGUNAKAN METODE LEAST SQUARE (TREND LINEAR)
    
    # 1. Ambil data penggunaan bahan per hari
    cur.execute("""
        SELECT 
            sb.id as bahan_id,
            sb.nama_bahan,
            sb.kategori,
            sb.satuan,
            sb.jumlah as stok_tersedia,
            sb.batas_minimum,
            sb.harga_terakhir,
            DATE(bk.tanggal) as tanggal,
            SUM(bk.jumlah) as jumlah_keluar
        FROM stok_bahan sb
        LEFT JOIN barang_keluar bk ON sb.id = bk.bahan_id 
            AND bk.tanggal >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        GROUP BY sb.id, sb.nama_bahan, sb.kategori, sb.satuan, 
                 sb.jumlah, sb.batas_minimum, sb.harga_terakhir, DATE(bk.tanggal)
        ORDER BY sb.id, bk.tanggal
    """)
    data_per_hari = cur.fetchall()
    
    # 2. Kelompokkan data per bahan
    bahan_dict = {}
    for row in data_per_hari:
        bahan_id = row['bahan_id']
        if bahan_id not in bahan_dict:
            bahan_dict[bahan_id] = {
                'nama_bahan': row['nama_bahan'],
                'kategori': row['kategori'],
                'satuan': row['satuan'],
                'stok_tersedia': row['stok_tersedia'],
                'batas_minimum': row['batas_minimum'],
                'harga_terakhir': row['harga_terakhir'],
                'data_harian': []
            }
        
        if row['tanggal'] is not None and row['jumlah_keluar'] is not None:
            bahan_dict[bahan_id]['data_harian'].append({
                'tanggal': row['tanggal'],
                'jumlah': row['jumlah_keluar']
            })
    
    # 3. Hitung forecast menggunakan Least Square untuk setiap bahan
    forecast_data = []
    total_estimasi_biaya = 0
    
    for bahan_id, bahan in bahan_dict.items():
        data_harian = bahan['data_harian']
        jumlah_hari_data = len(data_harian)
        
        if jumlah_hari_data == 0:
            # Tidak ada data
            penggunaan_rata_rata = 0
            total_keluar = 0
            prediksi_kebutuhan = 0
            periode_forecast = 0
        else:
            # METODE LEAST SQUARE (TREND LINEAR)
            # y = a + bx
            # a = Σy / n
            # b = Σxy / Σx²
            
            n = jumlah_hari_data
            total_keluar = sum([d['jumlah'] for d in data_harian])
            
            # Hitung penggunaan rata-rata per hari (untuk informasi)
            penggunaan_rata_rata = total_keluar / n
            
            # Hitung komponen Least Square
            sum_y = total_keluar  # Σy
            sum_x = 0             # Σx
            sum_xy = 0            # Σxy
            sum_x2 = 0            # Σx²
            
            for i, data in enumerate(data_harian, start=1):
                x = i  # Periode: 1, 2, 3, ..., n
                y = data['jumlah']
                
                sum_x += x
                sum_xy += x * y
                sum_x2 += x * x
            
            # Hitung a dan b
            a = sum_y / n
            b = sum_xy / sum_x2 if sum_x2 > 0 else 0
            
            # Prediksi untuk periode berikutnya (n+1)
            x_prediksi = n + 1
            prediksi_kebutuhan = a + (b * x_prediksi)
            
            # Pastikan prediksi tidak negatif
            prediksi_kebutuhan = max(0, prediksi_kebutuhan)
            
            periode_forecast = jumlah_hari_data
        
        # Kebutuhan beli
        kebutuhan_beli = max(0, prediksi_kebutuhan - bahan['stok_tersedia'] + bahan['batas_minimum'])
        
        # Estimasi biaya
        estimasi_biaya_bahan = kebutuhan_beli * bahan['harga_terakhir']
        total_estimasi_biaya += estimasi_biaya_bahan
        
        # Status stok
        if bahan['stok_tersedia'] < bahan['batas_minimum']:
            status = 'danger'
            status_text = 'Stok Rendah'
        elif bahan['stok_tersedia'] < (bahan['batas_minimum'] * 2):
            status = 'warning'
            status_text = 'Perlu Perhatian'
        else:
            status = 'success'
            status_text = 'Aman'
        
        forecast_data.append({
            'nama_bahan': bahan['nama_bahan'],
            'kategori': bahan['kategori'],
            'satuan': bahan['satuan'],
            'stok_tersedia': bahan['stok_tersedia'],
            'batas_minimum': bahan['batas_minimum'],
            'total_keluar': total_keluar,
            'jumlah_hari_data': jumlah_hari_data,
            'penggunaan_rata_rata': round(penggunaan_rata_rata, 2),
            'prediksi_kebutuhan': round(prediksi_kebutuhan, 2),
            'kebutuhan_beli': round(kebutuhan_beli, 2),
            'harga_satuan': bahan['harga_terakhir'],
            'estimasi_biaya': estimasi_biaya_bahan,
            'status': status,
            'status_text': status_text
        })
    
    # 4. Ringkasan per kategori
    cur.execute("""
        SELECT 
            kategori,
            COUNT(*) as jumlah_item,
            SUM(jumlah) as total_stok,
            SUM(CASE WHEN jumlah < batas_minimum THEN 1 ELSE 0 END) as item_rendah
        FROM stok_bahan
        GROUP BY kategori
    """)
    ringkasan_kategori = cur.fetchall()
    
    # 5. Riwayat transaksi 30 hari terakhir
    cur.execute("""
        SELECT 
            'Masuk' as tipe, 
            bm.tanggal, 
            sb.nama_bahan,
            bm.jumlah,
            sb.satuan,
            bm.keterangan,
            s.nama as supplier
        FROM barang_masuk bm
        LEFT JOIN stok_bahan sb ON bm.bahan_id = sb.id
        LEFT JOIN supplier s ON bm.supplier_id = s.id
        WHERE bm.tanggal >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        
        UNION ALL
        
        SELECT 
            'Keluar' as tipe, 
            bk.tanggal, 
            sb.nama_bahan,
            bk.jumlah,
            sb.satuan,
            bk.keterangan,
            bk.keperluan as supplier
        FROM barang_keluar bk
        LEFT JOIN stok_bahan sb ON bk.bahan_id = sb.id
        WHERE bk.tanggal >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        
        ORDER BY tanggal DESC
        LIMIT 50
    """)
    riwayat = cur.fetchall()
    
    # 6. Data untuk grafik pergerakan stok (7 hari terakhir)
    cur.execute("""
        SELECT 
            DATE(tanggal) as tanggal,
            SUM(CASE WHEN tipe = 'Masuk' THEN jumlah ELSE 0 END) as total_masuk,
            SUM(CASE WHEN tipe = 'Keluar' THEN jumlah ELSE 0 END) as total_keluar
        FROM (
            SELECT tanggal, jumlah, 'Masuk' as tipe FROM barang_masuk 
            WHERE tanggal >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            UNION ALL
            SELECT tanggal, jumlah, 'Keluar' as tipe FROM barang_keluar 
            WHERE tanggal >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        ) as transaksi
        GROUP BY DATE(tanggal)
        ORDER BY tanggal
    """)
    grafik_pergerakan = cur.fetchall()
    
    cur.close()
    conn.close()
    
    return render_template('laporan.html',
                         forecast_data=forecast_data,
                         total_estimasi_biaya=total_estimasi_biaya,
                         ringkasan_kategori=ringkasan_kategori,
                         riwayat=riwayat,
                         grafik_pergerakan=grafik_pergerakan)

# ==================== API ROUTES ====================

@app.route('/api/stok-summary')
@login_required
def api_stok_summary():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT kategori, SUM(jumlah) as total 
        FROM stok_bahan 
        GROUP BY kategori
    """)
    data = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(data)

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)