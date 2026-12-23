MAKEFLAGS += --silent
.PHONY: clean clean-test clean-pyc clean-build restart test test-all develop up down dev-server help build
.DEFAULT_GOAL := help
define BROWSER_PYSCRIPT
import os, webbrowser, sys
try:
	from urllib import pathname2url
except:
	from urllib.request import pathname2url

webbrowser.open("file://" + pathname2url(os.path.abspath(sys.argv[1])))
endef
export BROWSER_PYSCRIPT

define PRINT_HELP_PYSCRIPT
import re, sys

for line in sys.stdin:
	match = re.match(r'^([a-zA-Z_-]+):.*?## (.*)$$', line)
	if match:
		target, help = match.groups()
		print("%-20s %s" % (target, help))
endef
export PRINT_HELP_PYSCRIPT
BROWSER := python -c "$$BROWSER_PYSCRIPT"

help:
	@python -c "$$PRINT_HELP_PYSCRIPT" < $(MAKEFILE_LIST)

clean: clean-build clean-pyc clean-test ## remove all build, test, coverage and Python artifacts

clean-build: ## remove build artifacts
	rm -fr build/
	rm -fr dist/
	rm -fr .eggs/
	find . -maxdepth 3 -name '*.egg-info' -exec rm -fr {} +
	find . -maxdepth 3 -name '*.egg' -exec rm -f {} +

clean-pyc: ## remove Python file artifacts
	find stormpiper -path '*/node_modules' -prune -o -name '*.pyo' -o -name '*.pyc' -exec rm -f {} +

clean-test: ## remove test and coverage artifacts
	rm -fr .tox/
	rm -fr .coverage
	rm -fr htmlcov/
	rm -fr .pytest_cache
	rm -fr .mypy_cache

export COMPOSE_DOCKER_CLI_BUILD=1
export COMPOSE_FILE=docker-stack.yml

stack: ## write the docker-stack.yml file
	docker compose \
		-f docker-compose.develop.yml \
		-f docker-compose.dev-volume.yml \
		-f docker-compose.dev-environment.yml \
		config > docker-stack.yml

stack-ci: ## write the docker-stack.yml file for ci
	docker compose \
		-f docker-compose.gar-image-ci.yml \
		-f docker-compose.dev-postgis.yml \
		-f docker-compose.dev-environment-ci.yml \
		config > docker-stack.yml

stack-fe: ## make stack for front end development
	docker compose \
		-f docker-compose.develop.yml \
		-f docker-compose.dev-environment.yml \
		config > docker-stack.yml


stack-test: ## make stack for testing on local
	docker compose \
		-f docker-compose.develop.yml \
		-f docker-compose.dev-volume.yml \
		-f docker-compose.dev-environment.yml \
		-f docker-compose.dev-postgis.yml \
		config > docker-stack.yml

build: ## build the docker-stack.yml file
	docker compose build

restart: ## restart the redis server and the background workers
	docker compose restart redis bg_worker beat_worker

test: stack-test ## run the tests that call no outside service
	bash scripts/test.sh -m "not integration"

test-all: stack-test ## run every test, including those that call Earth Engine, ArcGIS and the email service
	bash scripts/test.sh

# The app runs in the test container and reloads on a code change, so a run can
# use the one that an earlier run started.
smoke: stack-test init-test ## run the browser smoke test of the front end; it seeds the test database
	docker compose exec stormpiper-test python -c "from stormpiper.database.connection import engine; from stormpiper.tests.utils import seed_db; seed_db(engine)"
	docker compose exec -d -e PRE_START_PATH=/stormpiper/prestart-tests.sh stormpiper-test bash /start-reload.sh
	docker compose build smoke
	docker compose run --rm smoke

lint: clean
	bash scripts/lint.sh

init-test:
	docker compose up -d stormpiper-test postgis redis bg_worker
	docker compose exec stormpiper-test bash prestart-tests.sh

test-ci: stack-ci init-test ## run tests quickly with the default Python
	docker compose exec stormpiper-test pytest -xsv

coverage-ci: stack-ci init-test ## run tests on CI with the default Python
	docker compose exec stormpiper-test coverage run -m pytest -v

alert-dev-unreachable: stack-ci
	docker compose up -d stormpiper-test
	docker compose exec stormpiper-test python -m stormpiper.if_error "ERROR: Dev Site is not reachable."

alert-prod-unreachable: stack-ci
	docker compose up -d stormpiper-test
	docker compose exec stormpiper-test python -m stormpiper.if_error "ERROR: Prod Site is not reachable."

coverage: clean stack-test restart init-test ## check code coverage quickly with the default Python
	docker compose exec stormpiper-test coverage run -m pytest
	docker compose exec stormpiper-test coverage report -mi

typecheck: clean ## run static type checker
	mypy stormpiper/stormpiper

develop: clean stack build ## build the development environment

up: stack ## bring up the containers and run startup commands
	docker compose up

up-d: stack ## bring up the containers in '-d' mode
	docker compose up -d

up-test: stack-test init-test

up-fe-dev: stack-fe ## bring up the containers without mounting volumes for `npm run dev`
	docker compose up

up-fe-watch: up ## bring up the containers with mounted volumes for `npm run watch`

down: ## bring down the containers
	docker compose down

down-v: ## bring down the containers and detach volumes
	docker compose down -v

dev-server: stack ## start a development server
	docker compose up stormpiper-pod

cluster: ## bring up local kubenertes cluster
	bash scripts/local_cluster.sh

fe-dev:
	( cd stormpiper/stormpiper/spa && npm run dev )

fe-watch:
	( cd stormpiper/stormpiper/spa && npm run watch )
