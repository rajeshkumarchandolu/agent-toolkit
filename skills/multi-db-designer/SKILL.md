---
name: multi-db-designer
description: Design the database of an application from its screens or requirements - a database/ folder with one subfolder per database (Postgres, MySQL, Oracle, SQLite) and one Flyway-style SQL file per module, with no foreign keys across modules and matching reference types. Use when a new product needs a database, and when creating or changing tables, migrations, indexes or aggregation queries.
---

# Multi-DB designer

From screens to SQL files. Every table belongs to one module, and no module depends on another in the database, so
any module can be changed, added or moved out on its own.

## Input

Any of these is enough to start:

- requirements or a design document, such as `docs/backend-design.md`;
- UI screens: screenshots, a design brief, a `.penpot` export, running pages, or the user's description of them;
- existing tables or migrations. Start from them: do not change or drop one without agreement.

You also need the databases to support, with their versions. Take them from the project, or ask. With no preference,
use Postgres. Write only the ones asked for.

## Output

```
database/                      # at the root of the project, or of the monorepo
  design.md                    # modules, tables, references between modules, screen mapping
  postgres/
    V001__products.sql         # one file per module
    V002__orders.sql
  mysql/                       # same files and versions, MySQL SQL
  oracle/
```

- A file holds everything of one module: its tables, constraints and indexes, and nothing of another module.
- Names follow Flyway: `V<number>__<module>.sql`. A version number is used once, across all modules.
- Every database folder has the same files, so version 2 means the same change everywhere.

## Steps

1. **Read every screen and requirement.** For each, list what it shows, searches, sorts, filters and changes.
2. **Group the data into modules,** or take the module split already agreed. A module is a part of the business that
   could change on its own, not a screen. Start with few: things that must change in one transaction belong together.
3. **Ask what the screens do not show,** one topic at a time: business rules, states and who changes them, history to
   keep, deletion, how much data. Never invent a business rule.
4. **Design the tables,** one module at a time.
5. **Write `database/design.md`** and show it: for each module its tables (columns, types, keys, constraints, indexes,
   references to other modules), and for each screen the columns or queries that serve it. A screen item with neither
   is a gap. Get approval.
6. **Write the SQL files,** and check them (below).

Before writing SQL, look up types and syntax with context7 for that database **and version**. Do not rely on memory.

## Tables

- Plural, `snake_case` names, unique across all modules. A reference column is `<thing>_id`.
- Every table has a primary key, and `created_at` and `updated_at` in UTC.
- One ID type, chosen once for the whole project, so references always match.
- Money is an integer in minor units with a currency column. Never floating point.
- Put rules in the database where it can hold them: `NOT NULL`, `UNIQUE`, `CHECK`, and foreign keys within a module.
- Index what the screens search and sort by, and every reference column.
- No table or column that no screen, rule or use case needs.

## Between modules: no foreign keys

A column that points at another module's row is a plain column. **No foreign key, join, view or trigger crosses
modules.** If a design has one, remove it and keep the column, with exactly the same type as the ID it points at.

```sql
-- V001__products.sql
CREATE TABLE products (
    id          uuid PRIMARY KEY,
    name        text NOT NULL,
    price_cents bigint NOT NULL CHECK (price_cents >= 0),
    currency    char(3) NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);

-- V002__orders.sql
CREATE TABLE orders (
    id          uuid PRIMARY KEY,
    product_id  uuid NOT NULL,              -- products.id: same type, no foreign key
    quantity    integer NOT NULL CHECK (quantity > 0),
    price_cents bigint NOT NULL,            -- copied: the price when ordered
    currency    char(3) NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX orders_product_id_idx ON orders (product_id);
```

The database no longer protects these references, so:

| Need | Do |
|---|---|
| Types must match | give the reference exactly the type and length of the ID, and list it in `design.md` |
| The row must exist | check through the other module's interface when writing |
| A value must not change later (price, product name on an order) | copy it into your own table |
| The other row may be deleted | prefer marking it deleted; decide and record what readers show when it is gone |

Changing an ID's type, or what a row means, still affects the modules that refer to it: change them together.

## Changing the design later

- **Not yet applied to any database that must keep its data:** edit the module's file.
- **Already applied:** never edit it. Add the next version, named after the module:
  `V007__orders__add_status.sql`. So a module is all the files with its name.
- A change that running code cannot read (rename, drop) takes two releases: add and copy first, remove later.
- A new module is a new file. It touches no other file.

## Check

Run it on a real database of each kind, using that database's official Docker image:

1. **Each module alone:** apply its files to an empty database. A failure means it depends on another module.
2. **All together:** apply every file in version order, as `flyway migrate` does with
   `-locations=filesystem:database/<database>`, or in the same order with the database's own client.
3. **References:** no foreign key joins two modules' tables, and each reference in `design.md` has the same type and
   length as its ID. Read this from the database's catalog, not from the files.

If a database cannot be run here, say that its files are unchecked. Once there is code, keep these checks as an
integration test (`TestStore_Schema_...`), and see it fail once on purpose.

## Applying them

The application applies `database/<database>/` at startup, in version order, recording each file with a checksum and
stopping if an applied one changed. Use Flyway instead if the project already does or a database team runs
migrations; the application then applies nothing, since each keeps its own history. A module split into its own
service applies only its own files to its own database.

## Aggregations

- **Within a module:** SQL in its store (its data access code).
- **Across modules:** ask each module through its interface and combine in code.
- **Too slow or too large for that:** a reporting module keeps its own summary tables, filled through the other
  modules' interfaces, with a way to rebuild them. Add this only when a real query needs it.

## Several databases

One design, separate SQL per database: no combined schema and no translator. Once there is code, a shared store test
run on every database is what shows they behave the same.
