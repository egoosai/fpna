<!-- STEP 01.01 INIT django -->
# 01 INIT
```shell
python -m venv env
source env/bin/activate
pip install django==5.2.19
django-admin startproject core .
```
<!-- STEP 01.02 git init -->
```shell
git init

cat > .gitignore <<'EOF'
# ---- Python ----
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
share/python-wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# ---- 虚拟环境 ----
.venv/
venv/
ENV/
env/
.python-version

# ---- Django ----
*.log
local_settings.py
db.sqlite3
db.sqlite3-journal
/media/
/staticfiles/
/static_root/
/collected_static/
*.pot
*.mo

# ---- Django migrations（可选，见下方说明）----
# *.pyc 已在上面处理；migrations 一般建议提交，不要 ignore

# ---- 测试 / 覆盖率 ----
.pytest_cache/
.coverage
.coverage.*
htmlcov/
.tox/
.nox/
coverage.xml
*.cover
.hypothesis/

# ---- 类型检查 / 缓存 ----
.mypy_cache/
.dmypy.json
dmypy.json
.pyre/
.ruff_cache/
.cache/

# ---- Jupyter ----
.ipynb_checkpoints/

# ---- 环境变量 / 密钥 ----
.env
.env.*
!.env.example
*.pem
*.key
*.crt

# ---- PostgreSQL 本地数据 / 备份 ----
*.dump
*.sql.gz
pgdata/

# ---- Bootstrap / 前端构建产物 ----
/node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
package-lock.json.bak
yarn.lock.bak
.sass-cache/
*.css.map
*.js.map
# 若用 django-compressor / 前端打包，产物目录：
/static/CACHE/
/static/dist/

# ---- IDE / 编辑器 ----
.idea/
.vscode/
*.swp
*.swo
*~

# ---- 操作系统 ----
.DS_Store
Thumbs.db
desktop.ini
EOF

git add .
git commit -m "init"
```
<!-- STEP 02 customer core_users.model-->
<!-- STEP 02.01 create core_users.model-->
```SHELL
mkdir apps
touch apps/__init__.py
mkdir -p apps/core_users
python manage.py startapp core_users apps/core_users
```
<!-- STEP 02.02 add core_users to INSTALLED_APPS-->
```
<!-- STEP 02 customer core_users.model-->
<!-- STEP 02.01 create core_users.model-->
```SHELL
mkdir apps
touch apps/__init__.py
mkdir -p apps/core_users
python manage.py startapp core_users apps/core_users
```
<!-- STEP 02.07 migrate and createsuperuser-->
```shell
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```
<!-- STEP 04.01 startapps -->
```shell
mkdir -p apps/bookstore
mkdir -p apps/blog
python manage.py startapp bookstore apps/bookstore
python manage.py startapp blog apps/blog
```