@echo off
echo ============================================
echo  开放 5000 端口防火墙规则（需管理员权限）
echo ============================================
netsh advfirewall firewall add rule name="Flask 植物数据系统" dir=in action=allow protocol=TCP localport=5000
echo.
echo 状态: %ERRORLEVEL%
pause
