---
name: go-modular-api-server
description: Build a Go API server as a modular monolith - an OpenAPI spec per module, generated handlers, TOML config, a Makefile that builds for Linux, Docker Compose with Postgres for local testing, one binary by default and any module deployable on its own later. Use when creating, extending or splitting a Go API server.
---

# Go modular API server

One repository, one `go.mod`, one binary. Each module owns its spec, code, config, tables and URL prefix, and meets
other modules only through a small Go type. `internal/app` connects them.

On an existing project, its own layout and libraries come first. Before using a library, look up its current
version and options with context7; do not rely on memory.

Examples use a shop: **product** (public catalog) and **order** (signed in, needs a product's price).

## Inputs

Build from `docs/backend-design.md`: stack and database, sign-in, outside services, each module (what users can do,
data, who may do it, business rules, what it needs from other modules, settings) and the use cases. The
`backend-developer` agent writes it. If it is missing or has gaps, ask the user; never invent a business rule.

## Phases

Each phase is finished when its check passes:

| Phase | Build | Check |
|---|---|---|
| 0. Requirements | `docs/backend-design.md` | no code |
| 1. Database | `database/`, with the `multi-db-designer` skill | the SQL files apply |
| 2. Contract | `go.mod`, `Makefile`, specs, codegen configs | `make generate` |
| 3. Skeleton | config, database, wiring, Docker, `database/embed.go`, schema test, boundary test; every operation returns `platform.ErrNotImplemented` | `make lint test build up`; `/healthz` is 200, operations are 501 |
| 4. One phase per module | store, handlers, tests of levels 1 to 3 | `make lint test test-integration test-component` |
| 5. End to end | end-to-end tests, `README.md` | `make lint test-all build up`, then the main use case against it |

`test-e2e`, and so `test-all`, fails until `test/e2e/` exists in phase 5.

## Stack

| Need | Use |
|---|---|
| HTTP | standard `net/http` mux, no web framework |
| Code from specs | `oapi-codegen`, pinned with `go get -tool` |
| Request validation | `oapi-codegen/nethttp-middleware` |
| Database | `database/sql`, driver chosen in config |
| TOML | `pelletier/go-toml` |
| Logging, lint | `log/slog`; `gofmt` and `go vet` only |

There is no official OpenAPI linter. Add no other linter unless asked.

## Layout

```
Makefile  Dockerfile  docker-compose.yaml  .dockerignore  README.md  go.mod
config/dev.toml
api/            common.yaml  <module>.yaml  codegen/{common,<module>}.yaml
cmd/server/     main.go                  # loads config, starts, stops
internal/app/   app.go  config.go        # the only package that knows every module
                schema_test.go           # integration test: the database skill's check
internal/platform/                       # config loading, token check, errors, database, logging
internal/platform/testdb/                # test database helpers
internal/platform/apitest/               # checks a response against a spec
internal/common/gen/                     # generated
internal/<module>/  module.go  config.go  handler.go  store.go  store_<db>.go  gen/   # service.go for real logic
database/       embed.go  <db>/V001__<module>.sql    # //go:embed */*.sql; also design.md
test/           boundary_test.go  e2e/
```

## New project, new module

```
go mod init github.com/<owner>/<project>
go get -tool github.com/oapi-codegen/oapi-codegen/v2/cmd/oapi-codegen@latest
go get github.com/oapi-codegen/nethttp-middleware github.com/jackc/pgx/v5 github.com/pelletier/go-toml/v2
```

Run `make generate`. Run `go mod tidy` only once the code that imports these exists: earlier, it removes them.

The tables and SQL files in `database/` come from the `multi-db-designer` skill (phase 1). `embed.go` there
declares `package database` and `var Files embed.FS`.

A new module needs: its spec, codegen config (with `import-mapping`), folder, SQL file, config section and field
in `AggregatorConfig`, `Register` call in `app.go`, and its name in the boundary test. The Makefile finds it by
itself, and `make generate-<module>` generates only that one.

## Specs and code

- `common.yaml` holds only shared pieces (`Error`, security schemes) and `paths: {}`.
- A module spec is complete on its own, sets `servers: [{url: /api/v1}]` and borrows shared pieces with
  `$ref: "common.yaml#/components/..."`. Specs are never merged.
- `Error` is `{code, message}`.
- A module spec with secured operations declares the scheme itself:
  `components.securitySchemes.bearerAuth: {$ref: "common.yaml#/components/securitySchemes/bearerAuth"}`.
- Public operations have `security: []`.

```yaml
# api/codegen/order.yaml
package: gen
output: internal/order/gen/api.gen.go
generate: {std-http-server: true, strict-server: true, models: true, embedded-spec: true}
import-mapping:
  common.yaml: github.com/<owner>/<project>/internal/common/gen
```

```yaml
# api/codegen/common.yaml
package: gen
output: internal/common/gen/api.gen.go
generate: {models: true, embedded-spec: true}
output-options: {skip-prune: true}
```

Never edit `gen/`. Commit it.

## Modules

`module.go` is the module's whole public face: what it offers, what it needs, and `Register`.

```go
// ProductCatalog is all the order module needs from the product module.
type ProductCatalog func(ctx context.Context, productID string) (priceCents int64, err error)

func Register(mux *http.ServeMux, db *sql.DB, driver string, auth openapi3filter.AuthenticationFunc,
	cfg OrderConfig, catalog ProductCatalog) error {
	st, err := newStore(driver, db) // the store_<db>.go for this database, or an error
	if err != nil {
		return err
	}
	spec, err := gen.GetSpec()
	if err != nil {
		return err
	}
	validate := middleware.OapiRequestValidatorWithOptions(spec, &middleware.Options{
		Options:               openapi3filter.Options{AuthenticationFunc: auth},
		ErrorHandlerWithOpts:  platform.ValidationError,
		SilenceServersWarning: true,
	})
	strict := gen.NewStrictHandlerWithOptions(handler{st, cfg, catalog}, nil, gen.StrictHTTPServerOptions{
		RequestErrorHandlerFunc:  platform.BadRequest,
		ResponseErrorHandlerFunc: platform.InternalError,
	})
	gen.HandlerWithOptions(strict, gen.StdHTTPServerOptions{
		BaseURL: "/api/v1", BaseRouter: mux, Middlewares: []gen.MiddlewareFunc{validate},
		ErrorHandlerFunc: platform.BadRequest, // bad path and query parameters
	})
	return nil
}
```

### Across modules

- A module offers or needs a function type for one method, an interface for more. A module that offers something
  returns it from `Register` (product returns a value with a `Price` method).
- A module never sees another's errors. "Not found" across the seam is `platform.ErrNotFound`, which the offering
  module's error wraps and the caller checks with `errors.Is`.

### Errors and sign-in

- Set all four error handlers (see `Register`), or errors come back as plain text.
- Clients get the `Error` shape with a short message, never the validator's schema dump or an internal error. Log
  internal errors.
- In `ValidationError`, check `errors.As(err, new(*http.MaxBytesError))` first and answer 413. Otherwise an oversized
  body is reported as 401 "not signed in".
- A handler not yet written returns `platform.ErrNotImplemented`, which `InternalError` answers with 501.
- The token check lives in `platform`, imports no module, and passes the user on with `*r = *r.WithContext(...)`. A
  stand-in check is fine while building, but say so loudly in the handover.
- A public module's `Register` takes no `auth`. A module with no settings yet has an empty config type and section.

### Data

- Queries use parameters and touch only the module's tables. A user's record is read with the user in the `WHERE`.
- A rule that depends on stored data (a free copy, enough stock) is enforced inside one store method, in a
  transaction that locks what it reads, and is tested with concurrent calls.

## Database: pluggable

The code uses `database/sql` only. The config picks the database:

```toml
[database]
driver = "postgres"          # postgres, mysql, sqlite or oracle
url    = "..."               # DATABASE_URL overrides it
```

`platform/db.go` imports the drivers and holds:

- `Open(driver, url)`: maps the name to the registered driver and opens it. An unknown name stops the start.
- `NewDB(ctx, cfg)`: opens, sets the pool and pings.
- `Migrate(ctx, db, driver, files)`: applies `<driver>/*.sql` from `database.Files`, in version order.

It records each applied file with a checksum and stop if it changed. They hold a database lock so that several
copies can start together (Postgres: `pg_advisory_xact_lock`; MySQL: `GET_LOCK`, and its schema changes cannot be
rolled back).

| Database | Driver (pure Go) | Registered as |
|---|---|---|
| Postgres | `github.com/jackc/pgx/v5/stdlib` | `pgx` |
| MySQL | `github.com/go-sql-driver/mysql` | `mysql` |
| SQLite | `modernc.org/sqlite` | `sqlite` |
| Oracle | `github.com/sijms/go-ora/v2` (not `godror`, which needs C) | `oracle` |

### One store per database

**A driver swap does not translate SQL.** Placeholders, returning a new ID, upserts, locks and column types differ.
So the store is the plug point:

- `store.go` declares a `store` interface in the module's own terms (`create`, `get`); handlers use only that.
- `store_<db>.go` implements it for one database, and `Register` picks it by the configured driver.
- The SQL files are per database too.
- Write only the databases the project uses, one to start with. Adding one means a store file, its SQL files, its
  driver and a test run; no handler or spec changes.

### The shared store test

**This is how the database is managed: one test per module, written against the `store` interface and run on every
supported database.** It is what stops the implementations drifting apart.

```go
//go:build integration

// internal/order/store_test.go
func TestStore_Contract(t *testing.T) {
	for driver, url := range testdb.URLs(t) { // every database the project supports
		t.Run(driver, func(t *testing.T) {
			st, err := newStore(driver, testdb.Open(t, driver, url))
			if err != nil {
				t.Fatal(err)
			}
			testStore(t, st) // all behaviour, through the interface only
		})
	}
}
```

What it covers:

- `testStore` covers every method: what is saved is read back, a missing record gives the module's own not-found
  error, one user cannot read another's record, and unique or other constraints behave the same everywhere.
- It never contains SQL or a `switch` on the driver. If it needs one, the implementations do not behave alike.
- A new store method gets its case here first, then its implementation for each database.

Test databases, from `platform/testdb`:

- `URLs(t)` maps each driver to its URL from the environment (`TEST_POSTGRES_URL`, `TEST_MYSQL_URL`; SQLite a
  temporary file).
- `Open(t, driver, url)` gives each test its own new database, with the SQL files applied, and dropped afterwards, so a test sees only
  the seed data and its own writes. For Postgres: connect to `url`, `CREATE DATABASE` with a random lower-case name,
  connect to that, and `DROP DATABASE ... WITH (FORCE)` in `t.Cleanup`.
- A test fails, rather than skips, when a supported database is missing. Compose provides them, and
  `make test-integration` starts them first.
- Run the end-to-end tests on each database too. A database whose tests do not pass is not supported.

## Config, wiring and startup

Each module owns a config type with a `Validate` method. `app/config.go` collects them:

```go
type AggregatorConfig struct {
	Server   platform.ServerConfig   `toml:"server"`
	Database platform.DatabaseConfig `toml:"database"`
	Log      platform.LogConfig      `toml:"log"`
	Product  product.ProductConfig   `toml:"product"`
	Order    order.OrderConfig       `toml:"order"`
}
```

`config/dev.toml` sets:

- `[server] address = ":8080"` (all interfaces, or Docker cannot reach it);
- `[database]`, `[log]` and a section per module.

Unknown keys (`DisallowUnknownFields`) and invalid values stop the start. No real secrets go in the file: an
environment variable such as `DATABASE_URL` overrides it.

When web apps on other origins call the API, `[server] allowed_origins` lists them, and a small middleware in
`platform` answers the CORS preflight and headers for those origins only.

`app.New(ctx, cfg, db)` applies the SQL files, creates the mux, adds `/healthz`, calls each `Register` (passing
`products.Price` to order) and wraps the mux in the request ID middleware. Do not put every module's handler into one
server struct: operation names clash and the entry point depends on generated code.

`platform` also holds `Healthz(mux, db)` (pings the database) and `Serve(ctx, address, handler)`, so that every entry
point shares them.

`main.go` loads, connects and starts:

```go
func main() {
	path := flag.String("config", "config/dev.toml", "path to the TOML config file")
	flag.Parse()
	cfg, err := app.LoadConfig(*path)
	if err != nil {
		log.Fatalf("load config: %v", err)
	}
	slog.SetDefault(platform.NewLogger(cfg.Log))

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	db, err := platform.NewDB(ctx, cfg.Database)
	if err != nil {
		log.Fatalf("database: %v", err)
	}
	defer db.Close()
	handler, err := app.New(ctx, cfg, db)
	if err != nil {
		log.Fatalf("start modules: %v", err)
	}

	if err := platform.Serve(ctx, cfg.Server.Address, handler); err != nil {
		log.Fatal(err)
	}
}
```

`platform.Serve` has the timeouts, the body limit and the clean stop:

```go
func Serve(ctx context.Context, address string, handler http.Handler) error {
	server := &http.Server{
		Addr:              address,
		Handler:           http.MaxBytesHandler(handler, 1<<20), // raise for uploads
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       15 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       time.Minute,
	}
	done := make(chan struct{})
	go func() {
		defer close(done)
		<-ctx.Done() // Ctrl+C, or the container being stopped
		wait, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		if err := server.Shutdown(wait); err != nil {
			slog.Error("shutdown", "error", err)
		}
	}()
	slog.Info("server starting", "address", server.Addr)
	if err := server.ListenAndServe(); !errors.Is(err, http.ErrServerClosed) {
		return err
	}
	<-done // let requests in flight finish
	return nil
}
```

## Build and run

The Makefile is the way everything is built. It finds modules from `api/*.yaml`.

```make
MODULES := $(filter-out common,$(basename $(notdir $(wildcard api/*.yaml))))
CONFIG  ?= config/dev.toml
OS      ?= linux
ARCH    ?= amd64
GOBUILD  = CGO_ENABLED=0 GOOS=$(OS) GOARCH=$(ARCH) go build -trimpath -o bin/$(OS)-$(ARCH)
export DATABASE_URL ?= postgres://app:app@localhost:5432/app?sslmode=disable
# one TEST_<DB>_URL per supported database; each test creates its own database there
export TEST_POSTGRES_URL ?= $(DATABASE_URL)

.PHONY: generate lint test test-integration test-component test-e2e test-all build run db up down reset

generate: generate-common $(addprefix generate-,$(MODULES))
generate-%:
	@mkdir -p internal/$*/gen
	go tool oapi-codegen -config api/codegen/$*.yaml api/$*.yaml
lint:
	@test -z "$$(gofmt -l .)" || (gofmt -l . && exit 1)
	go vet -tags=integration,component,e2e ./...
test:
	go test -race ./...
test-integration: db
	go test -count=1 -race -tags=integration -run '^TestStore_' ./internal/...
test-component: db
	go test -count=1 -race -tags=component -run '^TestComponent_' ./internal/...
test-e2e: db
	go test -count=1 -race -tags=e2e ./test/e2e/...
test-all: test test-integration test-component test-e2e
build: generate
	$(GOBUILD)/server ./cmd/server
build-%: generate
	$(GOBUILD)/$* ./cmd/$*
run: generate db
	go run ./cmd/server -config $(CONFIG)
db:
	docker compose up -d --wait db
up:
	docker compose up --build --wait
down:
	docker compose down
reset:
	docker compose down -v
```

Builds are for Linux whatever machine makes them. `CGO_ENABLED=0` means every dependency must be pure Go.

## Docker

A tester needs only Docker: `docker compose up --build`.

```dockerfile
FROM --platform=$BUILDPLATFORM golang:1.26-alpine AS build
ARG TARGETOS TARGETARCH CMD=server
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH go build -trimpath -o /app ./cmd/$CMD

FROM alpine
COPY --from=build /app /app
USER nobody
EXPOSE 8080
ENTRYPOINT ["/app"]
CMD ["-config", "/config/app.toml"]
```

```yaml
services:
  app:
    build: .
    ports: ["127.0.0.1:8080:8080"]
    volumes: ["./config/dev.toml:/config/app.toml:ro"]
    environment:
      DATABASE_URL: postgres://app:app@db:5432/app?sslmode=disable
    depends_on:
      db: {condition: service_healthy}
  db:
    image: postgres:18-alpine
    environment: {POSTGRES_USER: app, POSTGRES_PASSWORD: app, POSTGRES_DB: app}
    ports: ["127.0.0.1:5432:5432"]
    volumes: ["dbdata:/var/lib/postgresql"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U app"]
      interval: 2s
      retries: 30
volumes:
  dbdata:
```

- Match the Go image to `go.mod`, and the database image to production. The image holds no config.
- `.dockerignore` excludes `.git`, `.env` and `bin`.
- These files and the Makefile URLs are for Postgres; change them for another database. SQLite needs no `db`
  service, only a volume.
- `README.md` tells a tester how to start it, how to sign in and one request to try.

## Testing

Put a case on the lowest level that can catch it.

| Level | Proves | Real | Faked | File | Test name | Run |
|---|---|---|---|---|---|---|
| 1. Unit | rules in handlers and services | nothing | store, other modules | `<file>_test.go` | `Test<Type>_<Method>_<Outcome>` | `make test` |
| 2. Integration | the SQL, on every database | database | nothing | `store_test.go` | `TestStore_<Subject>` | `make test-integration` |
| 3. Component | one module over HTTP, meeting its spec | database, routes, validation | other modules | `component_test.go` | `TestComponent_<Module>_<Flow>` | `make test-component` |
| 4. End-to-end | a user's journey across modules | everything | outside services | `test/e2e/<journey>_test.go` | `TestE2E_<Actor><Goal>` | `make test-e2e` |

Levels 2 to 4 start with the build tag `//go:build integration`, `component` or `e2e`. Unit tests have no tag and
need no Docker. The names and files matter: the `make` targets select by them, and a misnamed test is silently not
run.

**1. Unit.** No mocking library: small fakes of the module's own interfaces in `fake_test.go`.

**2. Integration.** The shared store test from the Database section.

**3. Component.** Call `Register` on a fresh mux, serve it with `httptest` and call every operation: success, bad
input, not signed in, another user's record, not found. Check responses against the module's spec
(`openapi3filter.ValidateResponse` with `Options.IncludeResponseStatus: true`, or an undocumented status passes).
Put that helper in `platform/apitest`.

**4. End-to-end.** Build the server with `app.New` on a `testdb.Open` database and follow one user from start to finish, passing each result to
the next call: `TestE2E_CustomerBuysAProduct` signs in, searches products, opens one, places an order and reads
it back. Include what must be refused. Take the scenarios from the use cases in `docs/backend-design.md`, and only
call endpoints that exist.

### Every change brings its tests

| Change | Add or update |
|---|---|
| Business rule, validation in code | unit |
| New or changed query or store method | integration (case first), and the fake |
| New or changed endpoint | component |
| New or changed user journey | end-to-end |
| Bug fix | first a test that fails, on the lowest level that shows it |

Do not delete or loosen a test to make it pass. If the behaviour really changed, say so.

## Done means

- `make generate` changes nothing, and `make lint test-all build` passes.
- **Boundary test** (unit level, `test/boundary_test.go`): `go list -deps` on each module fails if it reaches another,
  or if `platform` or `common` reaches any. See it fail once on purpose.
- `make up` starts, and the main use case works against it.
- The handover reports each level's result and what was not checked. Code generation is not a full check of a spec
  against OpenAPI.

## Splitting a module out (only when asked)

First run more copies of the whole binary behind a load balancer (shared database, no state in memory). Split only
if that is not enough:

1. Add `cmd/product/` and `cmd/order/`, each registering one module and using `platform.Healthz` and `Serve`. Each
   has its own config type and TOML file: unknown keys are refused, so `dev.toml` cannot be reused.
2. Give order a `ProductCatalog` that calls `GET /api/v1/products/{id}`, with a timeout.
3. Route each URL prefix to its service at the gateway. `cmd/server` keeps working.

No module code changes.
