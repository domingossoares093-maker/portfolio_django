# Portfolio — Versaun Python / Django

Portfolio ida ne'e uluk halo ho PHP + MySQL. Agora muda ona ba **Python 3.11 + Django 5**.
Template, kór, font, animasaun no dadus hotu hanesan ho versaun PHP.
Iha mós menu foun rua: **Rai Projetu** no **Kria CV**.

| | PHP (uluk) | Django (agora) |
|---|---|---|
| Linguajen | PHP 8 | Python 3.11.8 |
| Database | MySQL | **SQLite** (default) ka **PostgreSQL** |
| Admin | `/admin/` | `/admin/` (hanesan) |
| Upload | `uploads/` | `uploads/` (hanesan, file sira la muda) |

---

## 1. Instala (Windows)

1. Instala **Python 3.11.8** no marka **"Add Python to PATH"**.
2. Extrai zip ne'e.
3. Klik dala rua iha **`1_SETUP.bat`**. Ida ne'e halo dala ida deit.
4. Klik dala rua iha **`2_INISIA.bat`**. Browser sei loke `http://127.0.0.1:8000/`.

### Instala manuál (Windows / Linux / Mac)

```bash
python -m venv .venv
.venv\Scripts\activate           # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # Linux/Mac: cp .env.example .env
python manage.py migrate
python manage.py runserver
```

## 2. Login admin

- URL: `http://127.0.0.1:8000/admin/`
- Username: **admin**
- Password: hanesan ho iha PHP. Ida ne'e la'o se biblioteka `bcrypt` instala ona (`1_SETUP.bat` instala ona).
- Atu troka ka haluha password:
  ```bash
  python manage.py changepassword admin
  ```
- Admin teknikal Django (opsionál): `http://127.0.0.1:8000/django-admin/`

## 3. Database: SQLite ka PostgreSQL

### SQLite (default)
La presiza buat ida. Dadus hotu iha file **`db.sqlite3`**. Dadus husi PHP (perfil, projetu, habilidade, edukasaun, experiénsia, familia, galeria) hatama ona.

### PostgreSQL
1. Instala PostgreSQL no kria database:
   ```sql
   CREATE DATABASE portfolio_db ENCODING 'UTF8';
   ```
2. Instala driver:
   ```bash
   pip install psycopg2-binary
   ```
3. Edita `.env`:
   ```
   DB_ENGINE=postgres
   DB_NAME=portfolio_db
   DB_USER=postgres
   DB_PASSWORD=ita-nia-password
   DB_HOST=127.0.0.1
   DB_PORT=5432
   ```
4. Kria tabela no muda dadus husi SQLite ba PostgreSQL:
   ```bash
   # (a) Ho DB_ENGINE=sqlite: esporta dadus
   python manage.py dumpdata --exclude contenttypes --exclude auth.permission --exclude sessions -o dadus.json
   # (b) Troka .env ba DB_ENGINE=postgres, depois:
   python manage.py migrate
   python manage.py loaddata dadus.json
   ```

## 4. Hatama fali dadus husi MySQL (PHP)

Se dadus iha MySQL foun liu fali `db.sqlite3`:

1. Iha phpMyAdmin, esporta database portfolio hanesan **SQL**.
2. Kopia folder `uploads/` husi projetu PHP ba projetu ne'e.
3. Hala'o:
   ```bash
   python manage.py import_php_sql portfolio_export.sql --replace
   ```
   `--replace` hamoos uluk dadus portfolio iha database, depois hatama dadus husi SQL.

## 5. Menu foun

### 📁 Rai Projetu (`Projetu & CV → Rai Projetu Foun`)
- Informasaun kompletu: kategoria, status, teknolojia, papél, kliente, data.
- Imajen kapa no **screenshot barak** (galeria).
- **Upload file**: `.zip`, `.rar`, `.pdf`, `.docx`, `.pptx`, `.sql` no seluk. Kada file bele **públiku** ka **privadu**.
- Link demo, GitHub no vídeo YouTube.
- Kada projetu iha pájina rasik: `/projetu/<naran>/`. Lista hotu iha `/projetu/`.

### 📄 Kria CV (`Projetu & CV → Kria CV`)
- CV foti automátiku husi Perfil, Experiénsia, Edukasaun, Habilidade no Projetu (projetu ne'ebé marka "Hatama iha CV").
- Hatama **Lian**, **Sertifikadu** no **Referénsia** direta iha pájina ne'e.
- Template 10, kór, identidade no asinatura iha menu rasik (haree okos).
- **Download PDF**: sistema kria file PDF A4 direta ho Microsoft Edge / Chrome (headless). Se browser la iha iha fatin padraun, hakerek dalan iha `.env`: `PDF_BROWSER=C:\...\msedge.exe`.
- Opsionál: publika CV iha `/cv/` no uza CV ne'e ba butaun "Download CV" iha portfolio.

### 🪪 Identidade Pesoál (`Projetu & CV → Identidade Pesoál`)
- Naran aman / inan, relijiaun, seksu, estadu sivíl, nasionalidade, tipu raan, altura, todan, hobi.
- Orijen: Aldeia, Suku, Postu Administrativu, Munisípiu.
- Dokumentu: Nº BI, Kartaun Eleitorál, Pasaporte, Karta kondusaun (marka "sensível": la hatudu iha CV se ita la marka).
- Kada dadus iha checkbox **"Hatudu iha CV"**.

### 🗂️ Template CV (10)
Klásiku · Modernu · Simples (ATS) · Elegante · Ezekutivu · Kriativu · Minimalista · Profisionál · Timeline · Kompaktu.
Haree pré-vizualiza kada template no klik **Uza template ne'e**.

### 🎨 Kór CV
- Troka kór **background**, kór prinsipál, kór aksentu no kór letra.
- Paleta pronta 12 (inklui "Kalan" ho background nakukun) no background rápidu 10.
- Pré-vizualiza muda kedas. Sistema avisa se letra difisil atu lee.

### 🔠 Letra & Pájina
- Troka medida letra CV (7–14 pt). Títulu, naran no foto muda hamutuk.
- Espasu: Kompaktu, Normál ka Luan.
- Pájina: **Automátiku** (hamenus uitoan se liu pájina ida uitoan), **Obriga pájina ida** (hamenus letra to'o tama), ka **La ajusta**.
- Butaun **"Medida di'ak liu ba pájina 1"** buka medida letra boot liu ne'ebé CV tama iha pájina ida.
- Pré-vizualiza hatudu kedas CV pájina hira.

### ✍️ Asinatura
- **Hakerek**: asina ho mouse, touchpad ka dedu (telefone/tablet).
- **Tipu naran**: hakerek naran, hili letra asinatura 6.
- **Upload foto**: foto asinatura iha papél. Sistema hasai background mutin.
- Fatin, data (mamuk = ohin) no testu deklarasaun mosu iha rohan CV.

### 📘 Matadalan
Guia pasu-ba-pasu iha laran sistema.

## 6. Estrutura

```
portfolio_django/
├── config/            # settings, urls
├── core/              # modelu, pájina públiku, CV, import_php_sql
├── dashboard/         # painel admin (/admin/)
├── templates/
│   ├── public/        # index (template PHP nian), projetu, CV
│   └── dashboard/     # pájina admin sira
├── static/            # imajen login
├── uploads/           # foto, CV, file projetu (hanesan PHP)
├── db.sqlite3         # database ho dadus husi PHP
├── 1_SETUP.bat
└── 2_INISIA.bat
```

## 7. Backup

Rai kópia husi `db.sqlite3` no folder `uploads/`. Ka:
```bash
python manage.py dumpdata --exclude contenttypes --exclude auth.permission -o backup.json
```

## 8. Online (produsaun)

Iha `.env`, troka `DEBUG=False`, hakerek `SECRET_KEY` foun, no hatama domain iha `ALLOWED_HOSTS` no `CSRF_TRUSTED_ORIGINS`. Uza PostgreSQL. Depois hala'o `python manage.py collectstatic`, no server `uploads/` + `staticfiles/` ho Nginx/Apache.
