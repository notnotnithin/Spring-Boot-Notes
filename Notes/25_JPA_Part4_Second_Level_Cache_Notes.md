# Spring Boot – JPA, Part 4: Second Level Cache (Spring Boot #25)

<!-- nav -->
⬅ [24 Spring Boot – JPA, Part 3: First Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/24_JPA_Part3_First_Level_Cache_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [26 Spring Boot – JPA, Part 5: Mapping Classes to Tables (DTO to Table)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/26_JPA_Part5_DTO_to_Table_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1rAoppmeNzzrrBnrvgq2mjlgke_gjCXQk/view?usp=drive_link (typed notes), handwritten notes https://drive.google.com/file/d/1q3SnpHRPu3DWsiKS-T8DAhNJjYjaJTD1/view?usp=drive_link. (The first level cache behaviour was verified by running; the Ehcache configuration below is as taught in the video.)

## 1. Quick overview of the first level cache

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    UserDetailsService userDetailsService;

    @PostMapping(path = "/user")
    public UserDetails insertUser(@RequestBody UserDetails userDetails) {
        return userDetailsService.saveUser(userDetails);
    }

    @GetMapping("/user/{id}")
    public UserDetails getUser2() {
        return userDetailsService.findByID(1L);
    }
}

@Service
public class UserDetailsService {

    @Autowired
    UserDetailsRepository userDetailsRepository;

    public UserDetails saveUser(UserDetails user) {
        return userDetailsRepository.save(user);
    }

    public UserDetails findByID(Long primaryKey) {
        return userDetailsRepository.findById(primaryKey).get();
    }
}
```

- 1st HTTP request (POST): the console shows the `INSERT`.
- 2nd HTTP request (GET): the console shows a `SELECT`.
- 3rd HTTP request (GET): **another `SELECT`.**

From the previous part we know that **each HTTP request creates a different `EntityManager` (session)** with its **own persistence context (first level cache).** So the cache does not survive between requests.

## 2. Second level (L2) caching: the goal

![L1 and L2](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/25_JPA_Part4_Second_Level_Cache_Notes-01.png)

The **second level cache lives at the `EntityManagerFactory` level, so it is shared by all sessions** (all HTTP requests and all users). A second GET for the same row is served from L2 without touching the DB.

## 3. The happy flow: what it takes to enable it

`pom.xml` (three dependencies):

```xml
<dependency>
    <groupId>org.ehcache</groupId>
    <artifactId>ehcache</artifactId>
    <version>3.10.8</version>
</dependency>

<dependency>
    <groupId>org.hibernate.orm</groupId>
    <artifactId>hibernate-jcache</artifactId>
    <version>6.5.2.Final</version>
</dependency>

<dependency>
    <groupId>javax.cache</groupId>
    <artifactId>cache-api</artifactId>
    <version>1.1.1</version>
</dependency>
```

(The video lists the Hibernate artifact as `org.hibernate:hibernate-jcache`; for Hibernate 6 the group id is `org.hibernate.orm`. Use the version that matches your Hibernate, which Boot's parent manages, and the Jakarta flavour of Ehcache: `ehcache` with the `jakarta` classifier for Hibernate 6.)

`application.properties`:

```properties
spring.jpa.properties.hibernate.cache.use_second_level_cache=true
spring.jpa.properties.hibernate.cache.region.factory_class=org.hibernate.cache.jcache.JCacheRegionFactory
spring.jpa.properties.javax.cache.provider=org.ehcache.jsr107.EhcacheCachingProvider
logging.level.org.hibernate.cache.spi=DEBUG
```

The entity:

```java
@Entity
@Cache(
    usage = CacheConcurrencyStrategy.READ_WRITE,
    region = "userDetailsCache"
)
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String email;

    // constructors, getters and setters
}
```

Behaviour:

1. **Insert:** the data goes directly to the DB; **no cache insertion or validation** happens.
2. **Get:** JPA checks **whether the data is present in the cache.** If yes, it is a **cache hit** and the data is returned. If not, it is a **cache miss:** JPA fetches from the DB **and puts it into the cache.**

So: 1st GET = miss (SELECT, fills L2), later GETs, from any request, = hits (no SELECT).

## 4. Understanding each piece

### 4.1 Why three dependencies?

| Dependency | Purpose |
|---|---|
| **`ehcache`** | provides the **core implementation of the second level caching** (the actual cache) |
| **`hibernate-jcache`** | the **Hibernate specific caching logic.** We use annotations over the entity like `@Cache` and `CacheConcurrencyStrategy`, so specific logic needs to be executed, and this library helps with that |
| **`cache-api` (JCache, JSR-107)** | provides the **interfaces** for JCache; Hibernate talks to these APIs. It gives **loose coupling:** we can change from Ehcache to another JCache compliant provider **without changing code** |

### 4.2 Properties

| Property | Meaning |
|---|---|
| `hibernate.cache.use_second_level_cache=true` | turn L2 on |
| `hibernate.cache.region.factory_class=...JCacheRegionFactory` | tells Hibernate to use the JCache class to manage caching (it bypasses the old `ehcache` factory class, using the `jcache` interface) |
| `javax.cache.provider=org.ehcache.jsr107.EhcacheCachingProvider` | which JCache provider to use (Ehcache) |
| `logging.level.org.hibernate.cache.spi=DEBUG` | see hits and misses in the log |

### 4.3 Region

**A region helps in the logical grouping of cached data.** For each region (group) we can apply a **different caching strategy:** eviction policy, TTL, cache size, concurrency strategy, etc. That gives **granular management** of cached data (an entity, a collection, or query results).

```java
@Entity
@Cache(usage = CacheConcurrencyStrategy.READ_WRITE, region = "userDetailsCache")
public class UserDetails { ... }

@Entity
@Cache(usage = CacheConcurrencyStrategy.READ_WRITE, region = "orderDetailsCache")
public class OrderDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String productName;
    private int quantity;
    private double price;

    // getters and setters
}
```

`ehcache.xml` (in `src/main/resources/`), one configuration per region:

```xml
<ehcache xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:noNamespaceSchemaLocation="http://www.ehcache.org/ehcache.xsd">

    <cache alias="userDetailsCache"
           maxElementsInMemory="100"
           timeToLiveSeconds="60"
           evictionStrategy="LIFO" />

    <cache alias="orderDetailsCache"
           maxElementsInMemory="1000"
           timeToLiveSeconds="200"
           evictionStrategy="FIFO" />
</ehcache>
```

(That XML is the classic Ehcache 2 syntax used in the video. Ehcache 3 with JCache has its own XML format, `<config>` / `<cache alias="...">` with `<expiry>` and `<heap>` elements, and is wired in with `hibernate.javax.cache.uri` / `spring.jpa.properties.hibernate.javax.cache.uri`. The idea is the same: size, time to live and eviction per region.)

## 5. `CacheConcurrencyStrategy`

| # | Strategy |
|---|---|
| 1 | `READ_ONLY` |
| 2 | `READ_WRITE` |
| 3 | `NONSTRICT_READ_WRITE` |
| 4 | `TRANSACTIONAL` |

### 5.1 `READ_ONLY`

**Good for static data which does not require any updates.** If we try to update the entity, an **exception** comes.

```java
@Entity
@Cache(usage = CacheConcurrencyStrategy.READ_ONLY, region = "userDetailsCache")
public class UserDetails { ... }

// an update endpoint
@PutMapping(path = "/user/{id}")
public UserDetails updateUser(@PathVariable Long id, @RequestBody UserDetails userDetails) {
    return userDetailsService.updateUser(id, userDetails);
}

public UserDetails updateUser(Long id, UserDetails user) {
    UserDetails existingUser = userDetailsRepository.findById(id).get();
    existingUser.setName(user.getName());
    existingUser.setEmail(user.getEmail());
    return userDetailsRepository.save(existingUser);          // fails on a READ_ONLY cached entity
}
```

### 5.2 `READ_WRITE`

- **During read:** it puts a **shared lock**; other reads can also acquire a shared lock, but **no write** operation.
- **During update:** it puts an **exclusive lock**; **other reads and writes are not allowed.**

Safe and consistent, a bit slower.

### 5.3 `NONSTRICT_READ_WRITE`

- **During read:** **no lock** is acquired at all.
- **During update:** after the transaction **commits successfully,** the cache entry is **marked invalidated** (not updated with fresh data).
- **Good for heavy read applications.** If an update and a read happen in parallel, there is a **chance that the read gets stale data.**

### 5.4 `TRANSACTIONAL`

- Acquires a **READ lock and also a WRITE lock.**
- **Updates the cache too,** after the transaction commits successfully.
- Any other **READ** during the cache lock **goes directly to the DB.**
- Any other **WRITE** during the cache lock **waits in a queue.**
- Needs a transaction manager that supports it (JTA).

| Strategy | Updates allowed | Locking | Stale reads | Use for |
|---|---|---|---|---|
| `READ_ONLY` | no (exception) | none | none | static / reference data |
| `READ_WRITE` | yes | read: shared, write: exclusive | no | general purpose |
| `NONSTRICT_READ_WRITE` | yes | none on read | **possible** | read heavy, tolerant to stale data |
| `TRANSACTIONAL` | yes | read and write locks, cache updated on commit | no | when full transactional consistency is needed |

## 6. L1 vs L2

| | First level | Second level |
|---|---|---|
| Scope | one `EntityManager` (one request) | the whole `EntityManagerFactory` (shared by all requests and users) |
| Default | always on | **off**, needs provider + properties + `@Cache` |
| Configuration | none | region, TTL, size, eviction, concurrency strategy |
| Risk | memory growth in long transactions | **stale data,** especially across several application instances (each instance has its own L2 unless you use a distributed cache) |

**In simple words:** the first level cache is each customer's own notepad. The second level cache is a shared whiteboard in the shop that all customers read first, and you decide how long things stay on it (TTL) and how many fit (size).

---

<!-- nav -->
⬅ [24 Spring Boot – JPA, Part 3: First Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/24_JPA_Part3_First_Level_Cache_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [26 Spring Boot – JPA, Part 5: Mapping Classes to Tables (DTO to Table)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/26_JPA_Part5_DTO_to_Table_Notes.md) ➡
<!-- nav -->
