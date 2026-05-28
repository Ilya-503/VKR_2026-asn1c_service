# ОПИСАНИЕ

Проект реализует сервис кодирования и декодирования ASN.1 сообщений: `JSON (JER) <-> DER`, с доступом из Python и через REST API.

Модули:

- `asn1c` — генерация C-кода из ASN.1 схем.
- `c_bridge` — C-библиотека `libasn1_bridge.so`, выполняет преобразования JER/DER.
- `python_bridge` — Python-обертка (`ctypes`) для вызова C-библиотеки.
- `api` — HTTP API (FastAPI) для encode/decode и получения списка поддерживаемых типов.

# УСТАНОВКА

## 1. Установка компилятора asn1c

Документация `asn1c`: [asn1c/README.md](./asn1c/README.md)  
Установка `asn1c` : [asn1c/INSTALL.md](./asn1c/INSTALL.md)

## 2. Компиляция ASN.1 схем

```bash
cd /home/ilya/vkr
bash src/tools/compile_asn1.sh
bash src/tools/build_lib.sh
```

## 3. Запуск сервиса

```bash
cd /home/ilya/vkr
python3 -m venv venv
source venv/bin/activate
python3 -m pip install -r src/api/requirements.txt
uvicorn src.api.server:app --host 0.0.0.0 --port 8000
```
