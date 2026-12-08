# Spring Boot – JPA, Part 5: Mapping Classes to Tables (DTO to Table) (Spring Boot #26)

<!-- nav -->
⬅ [25 Spring Boot – JPA, Part 4: Second Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/25_JPA_Part4_Second_Level_Cache_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [27 Spring Boot – JPA, Part 6: Association Types, One-to-One, Cascade and Fetch](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/27_JPA_Part6_One_to_One_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1JHs1Q3oLwfcVogOFiAbWdJzQauGCcCpY/view?usp=drive_link (typed notes), handwritten notes https://drive.google.com/file/d/1q3SnpHRPu3DWsiKS-T8DAhNJjYjaJTD1/view?usp=drive_link. The composite key and sequence examples were run on Spring Boot 3.5 with H2.

## 1. `spring.jpa.hibernate.ddl-auto`

This property tells Hibernate **how to create and manage the DB schema.**

| # | Value | Creates schema | Updates schema | Deletes schema | Details |
|---|---|---|---|---|---|
| 1 | `none` | no | no | no | does nothing. **Good for production** |
| 2 | `update` | yes | yes | no | updates the schema **without deleting any existing data or schema.** Good for the development environment |
| 3 | `validate` | no | no | no | at startup, **matches the entities against the DB schema.** If a mismatch is found, **throws an exception** |
| 4 | `create` | yes | yes | yes | **drops and re-creates** the schema during application startup |
| 5 | `create-drop` | yes | yes | yes | creates the schema at startup and **drops it when the application shuts down.** Generally the default for in memory databases like H2 |

```properties
spring.jpa.hibernate.ddl-auto=update
```

For real projects use `none` or `validate` with a migration tool (Flyway or Liquibase) in production; `update` can leave stale columns and is not safe there.

## 2. Mapping classes to tables

### 2.1 `@Table`

**Optional.** If not defined, Hibernate generates the table name from the entity name. It generally follows **CamelCase to UPPER_SNAKE_CASE** (with Spring Boot's default naming strategy): `UserDetails` becomes `USER_DETAILS` (DBs that are case insensitive show it in any case).

```java
@Target(TYPE)
@Retention(RUNTIME)
public @interface Table {
    String name() default "";
    String schema() default "";
    UniqueConstraint[] uniqueConstraints() default {};
    Index[] indexes() default {};
}
```

```java
@Table(name = "USER_DETAILS")
@Entity
public class UserDetails {
    // fields and their getters and setters
}
```

With a schema:

```java
@Table(name = "USER_DETAILS", schema = "ONBOARDING")
@Entity
public class UserDetails { ... }
```

With unique constraints:

```java
@Table(
    name = "USER_DETAILS",
    schema = "ONBOARDING",
    uniqueConstraints = {
        @UniqueConstraint(columnNames = "phone"),                  // single column unique constraint
        @UniqueConstraint(columnNames = {"name", "email"})         // composite unique constraint
    }
)
@Entity
public class UserDetails {

    @Id
    private Long id;
    private String name;
    private String email;
    private String phone;

    public UserDetails() { }
    // getters and setters
}
```

With indexes:

```java
@Table(
    name = "USER_DETAILS",
    schema = "ONBOARDING",
    uniqueConstraints = {
        @UniqueConstraint(columnNames = "phone"),
        @UniqueConstraint(columnNames = {"name", "email"})
    },
    indexes = {
        @Index(name = "index_phone", columnList = "phone"),                // index on a single column
        @Index(name = "index_name_email", columnList = "name, email")      // index on composite columns
    }
)
@Entity
public class UserDetails { ... }
```

These constraints and indexes are only created when Hibernate creates the schema (`create`, `update`); they document and enforce the schema for generated tables.

### 2.2 `@Column`

**Optional.** If not defined, JPA adds the column with default values (the column name is the field name converted the same way).

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    private Long id;

    @Column(name = "full_name", unique = true, nullable = false, length = 255)
    private String name;

    private String email;
    private String phone;

    public UserDetails() { }
    // getters and setters
}
```

Useful attributes: `name`, `unique`, `nullable`, `length`, `precision` / `scale` (decimals), `insertable`, `updatable`, `columnDefinition`.

## 3. Primary keys

![Key choices](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/26_JPA_Part5_DTO_to_Table_Notes-01.png)

### 3.1 `@Id` and `@GeneratedValue`

A **primary key must be unique, not null,** and is used to **uniquely identify each record.** The **`@Id`** annotation marks the field as the primary key. **Each entity can have only 1 primary key** (one `@Id` field, unless we use a composite key).

### 3.2 Composite primary keys

Rules to follow for **both** composite key approaches. The key class must:

1. be a **public** class,
2. **implement `Serializable`,**
3. have a **no-arg constructor,**
4. **override `equals()` and `hashCode()`.**

**Why override `equals` and `hashCode`?** JPA internally maintains the **first level cache** (and optionally the second level), and these caches use a **`HashMap`,** which relies on a **key** (generally the primary key becomes the key). So proper `equals()` and `hashCode()` are required.

**Why `Serializable`?** Unlike single primary keys like `String` or `Long`, a composite key is a **custom class,** so JPA needs to make sure it is properly serializable (for example to transfer over the network in a distributed cache).

**Approach 1: `@IdClass` with `@Id` on several fields**

```java
// I want these 2 columns to be the composite key: name + address
@Table(name = "user_details")
@IdClass(UserDetailsCK.class)
@Entity
public class UserDetails {

    @Id
    private String name;

    @Id
    private String address;

    private String phone;

    public UserDetails() { }
    // getters and setters
}

public class UserDetailsCK implements Serializable {

    private String name;
    private String address;

    public UserDetailsCK() { }

    @Override
    public boolean equals(Object obj) {
        if (this == obj) return true;
        if (!(obj instanceof UserDetailsCK)) return false;

        UserDetailsCK userCK = (UserDetailsCK) obj;
        return this.name.equals(userCK.name) && this.address.equals(userCK.address);
    }

    @Override
    public int hashCode() {
        return Objects.hash(name, address);
    }
}
```

The `@IdClass` has fields with the **same names and types** as the `@Id` fields in the entity. Lookup: `em.find(UserDetails.class, new UserDetailsCK(...))` (verified).

**Approach 2: `@EmbeddedId` and `@Embeddable`**

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @EmbeddedId
    private UserDetailsCK userDetailsCK;

    private String phone;

    public UserDetails() { }
    // getters and setters
}

@Embeddable
public class UserDetailsCK implements Serializable {

    private String name;
    private String address;

    public UserDetailsCK() { }

    @Override
    public boolean equals(Object obj) {
        if (this == obj) return true;
        if (!(obj instanceof UserDetailsCK)) return false;

        UserDetailsCK userCK = (UserDetailsCK) obj;
        return this.name.equals(userCK.name) && this.address.equals(userCK.address);
    }

    @Override
    public int hashCode() {
        return Objects.hash(name, address);
    }
}
```

| | `@IdClass` | `@EmbeddedId` |
|---|---|---|
| Key fields live in | the entity (each marked `@Id`) | the embeddable key class (one `@EmbeddedId` field) |
| Reading one part of the key | `entity.getName()` | `entity.getUserDetailsCK().getName()` |
| Queries | `name` | `userDetailsCK.name` |

### 3.3 `@GeneratedValue`

We know how to define a primary key; we can also define **how its value is generated.** By default primary key columns are **not auto filled.** It works with **`@Id`** (only for a **single primary key, not a composite one**).

**1. `GenerationType.IDENTITY`**

Each insert **generates a new identifier** (an auto increment field in the DB).

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String phone;

    public UserDetails() { }
    public UserDetails(String name, String phone) {
        this.name = name;
        this.phone = phone;
    }
    // getters and setters
}
```

**2. `GenerationType.SEQUENCE`**

Used to generate **unique numbers.** Speeds up efficiency when we **cache sequence values.** More control than `IDENTITY`.

```sql
CREATE SEQUENCE user_seq INCREMENT BY 25 START WITH 100 MAXVALUE 9999;
```

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(
        strategy = GenerationType.SEQUENCE,
        generator = "unique_user_seq"
    )
    @SequenceGenerator(
        name = "unique_user_seq",
        sequenceName = "db_seq_name",
        initialValue = 100,
        allocationSize = 5
    )
    private Long id;

    private String name;
    private String phone;

    public UserDetails() { }
    public UserDetails(String name, String phone) {
        this.name = name;
        this.phone = phone;
    }
    // getters and setters
}
```

| Attribute | Meaning |
|---|---|
| `name` | a unique name internal to JPA, which we can use in different entities |
| `sequenceName` | the name of the sequence **in the DB** (created by Hibernate, or use the name of one you created manually) |
| `initialValue` | the number the sequence starts from |
| `allocationSize` | Hibernate **pre-fetches this many ids beforehand** so it does not query the DB again and again. With `allocationSize = 5`, after 5 ids only, the next DB call is made for the sequence |

(Verified: with `initialValue = 100`, `allocationSize = 5`, seven inserts got ids `100` to `106`, with the sequence queried once per block of 5. Keep `allocationSize` equal to the sequence's `INCREMENT BY`, otherwise ids can overlap or skip.)

**Advantages of `SEQUENCE` over `IDENTITY`:**

1. **Custom logic** (start point, increment, etc.).
2. Sequence generation is **independent of the table,** so multiple tables can use it.
3. A **range of ids can be cached,** so we avoid hitting the DB each time a new id is required (with `IDENTITY`, the DB generates the next id during the insert, which needs an additional DB call, and it also **prevents Hibernate from batching inserts**).
4. **Better portability:** `IDENTITY` is very DB specific, `SEQUENCE` gives more consistent behaviour across DBs (MySQL has no sequences before 8 and works with `IDENTITY` or `TABLE`).

**3. `GenerationType.TABLE`**

The `@TableGenerator` annotation is used, but it is **very inefficient:**

- A **separate table** is created just for managing unique ids.
- Each time an id is required, a **SELECT then UPDATE** query is executed.
- **Complex concurrency handling:** when multiple operations happen in parallel it requires **lock / unlock,** which can lead to a **performance bottleneck.**
- In `SEQUENCE`, the DB handles it internally with an **atomic counter,** which is much more efficient.

`GenerationType.AUTO` lets the provider choose (Hibernate 6 uses a sequence if the DB supports it).

| Strategy | Id comes from | Pros | Cons |
|---|---|---|---|
| `IDENTITY` | DB auto increment column | simple | one DB call per insert, no insert batching, DB specific |
| `SEQUENCE` | DB sequence, ids cached in blocks | fast, shared, portable | needs DB sequences |
| `TABLE` | a helper table | works anywhere | slow, locking |

## 4. What comes next

- **Part 6:** association types in JPA: One-to-One (`@OneToOne`, unidirectional and bidirectional), One-to-Many (`@OneToMany` with `mappedBy` and `cascade`), Many-to-One (`@ManyToOne`), Many-to-Many (`@ManyToMany` with join tables); unidirectional vs bidirectional mappings; cascading operations (`CascadeType` options); orphan removal and fetch types (eager vs lazy loading). See [27 JPA Part 6](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/27_JPA_Part6_One_to_One_Notes.md) and [28 JPA Part 7](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/28_JPA_Part7_One_to_Many_Notes.md).
- **Part 7 onwards:** custom queries, criteria queries, pagination and sorting ([29](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/29_JPA_Part8_Derived_and_JPQL_Notes.md), [30](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/30_JPA_Part9_Native_and_Criteria_API_Notes.md), [31](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/31_JPA_Part10_Specification_API_Notes.md)).

**In simple words:** `@Table` and `@Column` tell Hibernate what to call things, `@Id` says which column identifies a row, `@GeneratedValue` says who makes the ids, and `ddl-auto` says whether Hibernate may build or change the tables for you.

---

<!-- nav -->
⬅ [25 Spring Boot – JPA, Part 4: Second Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/25_JPA_Part4_Second_Level_Cache_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [27 Spring Boot – JPA, Part 6: Association Types, One-to-One, Cascade and Fetch](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/27_JPA_Part6_One_to_One_Notes.md) ➡
<!-- nav -->
