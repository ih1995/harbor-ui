#! /bin/bash
# Programming and idea by : Iman Homayouni
# GitLab : http://gitlab.homayouni.info/
# Email : iman@homayouni.info
# Last update : Wed, 05 Nov 2025 11:53:51
# Harbor-UI [main branch]
# -------------------------------------------------------------------------------------------------------- #


# checking directory
[ "$(pwd)" != "/opt/harbor-ui" ] && echo -e "[!] You are not in /opt/harbor-ui" && exit 1

# change dir to temp
cd /tmp/

# download check-root-privilege project
git -c http.sslVerify=false clone https://gitlab.homayouni.info/homayouni/check-root-privilege -b main

# run check-root-privilege script
bash check-root-privilege/check-root-privilege.sh &> /dev/null
[ "$?" != "0" ] && echo 'Permission denied. use root user' && exit 1

# download find-os-version project
git -c http.sslVerify=false clone https://gitlab.homayouni.info/homayouni/find-os-version -b main

# run find-os-version script
bash find-os-version/find-os-version.sh | grep -i 'noble\|jammy\|focal' &> /dev/null
[ "$?" != "0" ] && echo 'Only noble distribution [Linux Ubuntu 24.04] supported' && exit 1

# back to orig dir
cd /opt/harbor-ui/

# update package header
apt-get update

# install some packages
apt-get install -y python3-flask python3-requests python3-flask-caching

# copy service file to /etc
cp harbor-ui.service /etc/systemd/system/

# reload daemon
systemctl daemon-reload

# run service at boot
systemctl enable harbor-ui.service

# finaly start service
systemctl start harbor-ui.service

# print msg on terminal
echo "[>] ------------------------------------------------------------------------------------- [<]"
echo "[>] You can see service status using : systemctl status harbor-ui.service"
echo "[>] You can config program using : /opt/harbor-ui/config.py"
echo "[>] You can access to dashboard using : http://0.0.0.0:5000"
echo "[>] ------------------------------------------------------------------------------------- [<]"
