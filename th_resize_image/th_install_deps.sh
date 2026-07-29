#!/bin/bash
# =============================================================
# Script cài đặt dependencies cho th_image_optimizer
# Chạy trên Ubuntu server
# =============================================================

echo "=== Cài đặt dependencies cho Image Optimizer ==="

# Cập nhật package list
sudo apt update

# Cài đặt pngquant (nén lossy PNG, giảm 50-80%)
sudo apt install -y pngquant

# Cài đặt jpegoptim (nén lossy/lossless JPEG)
sudo apt install -y jpegoptim

# Cài đặt Python dependencies
pip3 install Pillow

echo ""
echo "=== Kiểm tra phiên bản ==="
echo -n "pngquant: " && pngquant --version
echo -n "jpegoptim: " && jpegoptim --version
python3 -c "from PIL import Image; print('Pillow: OK')"

echo ""
echo "=== Cài đặt hoàn tất! ==="
echo "Sử dụng: python3 th_image_optimizer.py --help"
