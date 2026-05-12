#!/bin/bash
set -e

echo "[zenki's world] Initializing the realm..."
cd /app
python init_db.py
echo "[zenki's world] The realm is ready. Opening the gate on port 5000..."
exec python app.py
