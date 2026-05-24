from app import app  # Importe votre application Flask
import socket

# Obtenir l'adresse IP locale
hostname = socket.gethostname()
local_ip = socket.gethostbyname(hostname)

if __name__ == "__main__":
    print("=" * 60)
    print("🌐 AEROCHANGE MANAGER - ACCÈS RÉSEAU")
    print("=" * 60)
    print(f"URL sur ce PC: http://localhost:5000")
    print(f"URL sur le réseau: http://{local_ip}:5000")
    print("=" * 60)
    print("⚠️  Assurez-vous que le pare-feu autorise le port 5000")
    print("=" * 60)
    
    # Démarrer sur toutes les interfaces réseau
    app.run(debug=True, host='0.0.0.0', port=5000)