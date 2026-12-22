#!/bin/bash
# Liga o formulario de avisos do mapa. Pode rodar de novo sem problema.
set -e
R="${R:-https://raw.githubusercontent.com/chaaguinhas/estradas-ms-dados/main/site}"
N=/etc/nginx/sites-available/estradasms; W=/var/www/estradasms
[ -f $N ] || { echo "PAREI: nao achei $N"; exit 1; }
curl -fsSL $R/index.html -o /tmp/novo.html; curl -fsSL $R/avisos.py -o /tmp/avisos.py
grep -q 'id="ff"' /tmp/novo.html && grep -q foto /tmp/avisos.py || { echo "PAREI: o GitHub ainda tem a versao antiga, tente em 5 minutos"; exit 1; }
if ss -tln | grep -q '127.0.0.1:8791 ' && ! systemctl is-active -q estradas-avisos; then echo "PAREI: porta 8791 em uso"; exit 1; fi
install -m 755 /tmp/avisos.py /usr/local/bin/estradas-avisos
[ -f /etc/estradas-avisos ] || echo "TOPICO=estradasms-$(head -c 9 /dev/urandom | od -An -tx1 | tr -d ' \n')" > /etc/estradas-avisos
chmod 600 /etc/estradas-avisos
cat > /etc/systemd/system/estradas-avisos.service <<'U'
[Unit]
Description=Avisos do mapa de estradas
After=network-online.target
[Service]
EnvironmentFile=/etc/estradas-avisos
ExecStart=/usr/local/bin/estradas-avisos
DynamicUser=yes
StateDirectory=estradas-avisos
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
U
systemctl daemon-reload; systemctl enable -q estradas-avisos; systemctl restart estradas-avisos
echo 'limit_req_zone $binary_remote_addr zone=avisos:1m rate=6r/m;' > /etc/nginx/conf.d/estradas-avisos.conf
if ! grep -q 'location = /avisar' $N; then
  cp $N /root/estradasms.nginx.bak
  python3 - "$N" <<'P'
import sys,re
f=sys.argv[1];t=open(f).read()
b='''    location = /avisar {
        limit_req zone=avisos burst=5 nodelay;
        limit_req_status 429;
        client_max_body_size 1m;
        proxy_pass http://127.0.0.1:8791;
    }

'''
i=t.index('    location / {');open(f,'w').write(t[:i]+b+t[i:])
P
fi
sed -i 's/client_max_body_size 8k;/client_max_body_size 1m;/' $N
if ! nginx -t; then [ -f /root/estradasms.nginx.bak ] && cp /root/estradasms.nginx.bak $N; rm -f /etc/nginx/conf.d/estradas-avisos.conf; echo "Deu erro no nginx, desfiz"; exit 1; fi
systemctl reload nginx
cp $W/index.html /root/index-anterior.html; install -m 644 /tmp/novo.html $W/index.html; rm -f $W/contato.json
sleep 1; curl -fsS http://127.0.0.1:8791/ && echo && echo "PRONTO. Seu canal secreto:" && echo "https://ntfy.sh/$(cut -d= -f2 /etc/estradas-avisos)"
