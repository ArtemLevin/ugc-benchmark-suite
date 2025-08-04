#!/bin/bash

# Имя корневой директории
PROJECT_NAME="ugc-service"
echo "Создаём структуру проекта: $PROJECT_NAME"

# Создание основных папок и файлов
mkdir -p $PROJECT_NAME/{app,tests,docs,scripts,.github/workflows}

# Создание файлов в корне проекта
touch $PROJECT_NAME/{.dockerignore,.env.example,.gitignore,Dockerfile,docker-compose.yml,requirements.txt,requirements-test.txt,pytest.ini,README.md,setup.py}

# Создание структуры внутри app/
APP_DIR="$PROJECT_NAME/app"
mkdir -p $APP_DIR/{models,schemas,repositories,services,api/v1,middleware,cache}
touch $APP_DIR/{__init__.py,config.py,main.py,database.py,dependencies.py}

# models
touch $APP_DIR/models/{__init__.py,base.py,bookmark.py,like.py,review.py}

# schemas
touch $APP_DIR/schemas/{__init__.py,bookmark.py,like.py,review.py}

# repositories
touch $APP_DIR/repositories/{__init__.py,base.py,bookmark.py,like.py,review.py}

# services
touch $APP_DIR/services/{__init__.py,bookmark.py,like.py,review.py}

# api
touch $APP_DIR/api/{__init__.py}
touch $APP_DIR/api/v1/{__init__.py,routes.py,bookmarks.py,likes.py,reviews.py}

# middleware
touch $APP_DIR/middleware/{__init__.py,logging.py}

# cache
touch $APP_DIR/cache/{__init__.py,redis_client.py}

# tests
TESTS_DIR="$PROJECT_NAME/tests"
touch $TESTS_DIR/{__init__.py,conftest.py,test_bookmarks.py,test_likes.py,test_reviews.py,test_performance.py,test_integration.py}

# docs
touch $PROJECT_NAME/docs/api_documentation.md

# scripts
touch $PROJECT_NAME/scripts/{__init__.py,seed_data.py}

# .github workflows
touch $PROJECT_NAME/.github/workflows/ci.yml

echo "Структура проекта $PROJECT_NAME успешно создана!"
