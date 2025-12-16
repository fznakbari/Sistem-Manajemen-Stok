"""
Script helper untuk generate password hash
Gunakan script ini untuk membuat password baru atau reset password user
"""

from werkzeug.security import generate_password_hash

def generate_password(password):
    """Generate password hash"""
    hashed = generate_password_hash(password)
    return hashed

def main():
    print("=" * 60)
    print("PASSWORD HASH GENERATOR")
    print("Sistem Manajemen Stok Peci Batik Jogokariyan")
    print("=" * 60)
    print()
    
    password = input("Masukkan password yang ingin di-hash: ")
    hashed = generate_password(password)
    
    print()
    print("-" * 60)
    print("Password Hash:")
    print(hashed)
    print("-" * 60)
    print()
    print("Copy hash di atas dan gunakan untuk:")
    print("1. Update password di database")
    print("2. Insert user baru")
    print()
    print("Contoh SQL Query:")
    print(f"UPDATE users SET password = '{hashed}' WHERE username = 'admin';")
    print()

if __name__ == "__main__":
    main()