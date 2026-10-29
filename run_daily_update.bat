@echo off
chcp 65001 > nul
title Tự Động Cập Nhật Dữ Liệu Tài Chính - Vietnam Financial Portal

echo ===============================================================================
echo          HỆ THỐNG TỰ ĐỘNG CẬP NHẬT DỮ LIỆU TÀI CHÍNH & BÁO CÁO HTML
echo                         Dự án: Vietnam Stock Hub
echo ===============================================================================
echo.

cd /d "F:\Project\stockvn"

python daily_update.py

echo.
echo ===============================================================================
echo Đã hoàn tất cập nhật. Báo cáo mới nhất nằm tại: F:\Project\stockvn\report\
echo ===============================================================================
pause
