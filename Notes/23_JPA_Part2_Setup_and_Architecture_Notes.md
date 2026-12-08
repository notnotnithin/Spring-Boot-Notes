# Spring Boot – JPA, Part 2: Setup and JPA Architecture (Spring Boot #23)

<!-- nav -->
⬅ [22 Spring Boot – JPA, Part 1: JDBC and JdbcTemplate](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/22_JPA_Part1_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [24 Spring Boot – JPA, Part 3: First Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/24_JPA_Part3_First_Level_Cache_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1BlVZJak3YDyYQ63pvhaF5C4LqRoZDCQM/view?usp=drive_link (typed notes), handwritten notes https://drive.google.com/file/d/1q3SnpHRPu3DWsiKS-T8DAhNJjYjaJTD1/view?usp=drive_link (covering JPA Parts 2 to 5). The behaviour shown here was run on Spring Boot 3.5 with H2.

Prerequisite: [22 JPA Part 1: JDBC and JdbcTemplate](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/22_JPA_Part1_Notes.md).

## 1. ORM

**ORM (Object-Relational Mapping)** acts as a **bridge between Java objects and database tables.** Unlike JDBC, where we work with SQL, here we can **interact with the database using Java objects.**

**JPA (Java Persistence API)** is the standard (a set of **interfaces**); **Hibernate** is the most common **implementation** (JPA provider). Spring Data JPA sits on top and removes even more code.

## 2. The happy flow first

`pom.xml`:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-data-jpa</artifactId>
</dependency>
```

`application.properties`:

```properties
# database connection properties
spring.datasource.url=jdbc:h2:mem:userDB
spring.datasource.driver-class-name=org.h2.Driver
spring.datasource.username=sa
spring.datasource.password=
```

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    UserDetailsService userDetailsService;

    @GetMapping(path = "/test-jpa")
    public List<UserDetails> getUser() {
        UserDetails userDetails = new UserDetails("xyx", "xyz@conceptandcoding.com");
        userDetailsService.saveUser(userDetails);
        return userDetailsService.getAllUsers();
    }
}

@Service
public class UserDetailsService {

    @Autowired
    private UserDetailsRepository userDetailsRepository;

    public void saveUser(UserDetails user) {
        userDetailsRepository.save(user);
    }

    public List<UserDetails> getAllUsers() {
        return userDetailsRepository.findAll();
    }
}

@Repository
public interface UserDetailsRepository extends JpaRepository<UserDetails, Long> {
}

@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String email;

    // Constructors
    public UserDetails() { }

    public UserDetails(String name, String email) {
        this.name = name;
        this.email = email;
    }

    // Getters and setters
}
```

Output of `GET /api/test-jpa`:

```json
[ { "id": 1, "name": "xyx", "email": "xyz@conceptandcoding.com" } ]
```

No SQL written, no table created by hand: the table comes from the `@Entity`.

To view the in-memory DB, enable the H2 console:

```properties
spring.h2.console.enabled=true
spring.h2.console.path=/h2-console
```

Open `http://localhost:8080/h2-console` and log in with the JDBC URL `jdbc:h2:mem:userDB`.

It looks very simple, but **what is happening inside?**

## 3. JPA architecture and the components involved

![JPA architecture](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/23_JPA_Part2_Setup_and_Architecture_Notes-01.png)

`Persistence Unit` (1) is used to create an `EntityManagerFactory` (1:1), which creates many `EntityManager`s (1:Many); each `EntityManager` manages one `PersistenceContext` (1:1) holding many entities; the JPQL for those entities goes to the **Dialect**, which produces **SQL**, sent through the **JDBC driver** to the **DB.**

The pom dependency `spring-boot-starter-data-jpa` brings all of it (Hibernate as provider, Spring Data JPA, JDBC, and the transaction support).

### 3.1 Persistence Unit

A **logical grouping of entity classes which share the same configuration.** Configuration details like the **database connection properties** and the **JPA provider** (Hibernate etc.) are part of it. In plain JPA it is `persistence.xml`:

```xml
<persistence xmlns="http://xmlns.jcp.org/xml/ns/persistence" version="2.1">

    <persistence-unit name="persistentUnitNameHere" transaction-type="RESOURCE_LOCAL">

        <!-- Logical grouping of entity classes which all share the same configuration -->
        <class>com.conceptandcoding.entity.SampleEntity1</class>
        <class>com.conceptandcoding.entity.SampleEntity2</class>

        <!-- which JPA provider we want to use: Hibernate, OpenJPA, EclipseLink ... -->
        <provider>org.hibernate.jpa.HibernatePersistenceProvider</provider>

        <!-- DB connection properties -->
        <properties>
            <!-- specific provider dialect -->
            <property name="hibernate.dialect" value="org.hibernate.dialect.MySQL5Dialect" />

            <property name="javax.persistence.jdbc.driver" value="org.h2.Driver" />
            <property name="javax.persistence.jdbc.url" value="jdbc:h2:mem:userDB" />
            <property name="javax.persistence.jdbc.user" value="sa" />
            <property name="javax.persistence.jdbc.password" value="" />
            <!-- more properties here -->
        </properties>
    </persistence-unit>
</persistence>
```

In Spring Boot there is no `persistence.xml`; the same information comes from `application.properties`:

```properties
# database connection properties
spring.datasource.url=jdbc:h2:mem:userDB
spring.datasource.driver-class-name=org.h2.Driver
spring.datasource.username=sa
spring.datasource.password=

# define packages to scan
# (optional, Spring Boot looks for all @Entity, but still if we want a specific package lookup only)
spring.jpa.packages-to-scan=com.conceptandcoding.entity

# define provider
# (optional, Spring Boot automatically picks it based on the provider on the classpath)
spring.jpa.properties.jakarta.persistence.provider=org.hibernate.jpa.HibernatePersistenceProvider
spring.jpa.database-platform=org.hibernate.dialect.MySQL8Dialect

# transaction type, default is RESOURCE_LOCAL only
spring.jpa.properties.jakarta.persistence.transactionType=RESOURCE_LOCAL
```

(In Spring Boot 3 the property prefix is `jakarta.persistence`; the video used the older `javax.persistence` names. The dialect is auto detected from the JDBC URL, so you rarely set `database-platform`.)

### 3.2 EntityManagerFactory

Using the persistence unit configuration, the **`EntityManagerFactory` object is created during application startup.** If any property is not provided, the default one is picked and set. **1 `EntityManagerFactory` per persistence unit.** This class acts as a **factory to create `EntityManager` objects.**

Inside Spring this is done by `LocalContainerEntityManagerFactoryBean.createNativeEntityManagerFactory()`: it finds the `PersistenceProvider` (Hibernate), logs `Building JPA container EntityManagerFactory for persistence unit '...'`, and calls `provider.createContainerEntityManagerFactory(persistenceUnitInfo, jpaPropertyMap)`.

**What if we want to create the `EntityManagerFactory` manually?**

```java
@Configuration
public class AppConfig {

    @Bean
    public DataSource dataSource() {
        HikariDataSource dataSource = new HikariDataSource();
        dataSource.setDriverClassName("org.h2.Driver");
        dataSource.setJdbcUrl("jdbc:h2:mem:userDB");
        dataSource.setUsername("sa");
        dataSource.setPassword("");
        return dataSource;
    }

    @Bean
    public JpaVendorAdapter jpaVendorAdapter() {
        HibernateJpaVendorAdapter adapter = new HibernateJpaVendorAdapter();
        adapter.setGenerateDdl(true);
        adapter.setDatabasePlatform("org.hibernate.dialect.H2Dialect");
        return adapter;
    }

    @Bean
    public LocalContainerEntityManagerFactoryBean entityManagerFactory(
            DataSource dataSource, JpaVendorAdapter jpaVendorAdapter) {

        LocalContainerEntityManagerFactoryBean emf = new LocalContainerEntityManagerFactoryBean();
        emf.setDataSource(dataSource);
        emf.setJpaVendorAdapter(jpaVendorAdapter);
        emf.setPackagesToScan("com.conceptandcoding.learningspringboot.jpa");
        emf.setPersistenceUnitName("uniqueFactoryName");     // unique name for our EntityManagerFactory
        return emf;
    }
}
```

### 3.3 Transaction manager association with the `EntityManagerFactory`

In the persistence unit we specified the `transaction-type`, either:

- **`RESOURCE_LOCAL`** (default): the transaction manager manages transactions for **1 DB.**
- **`JTA`** (Java Transaction API): the transaction manager can manage a transaction that **spans multiple DBs** (needs things like XA data sources and two phase commit, a separate topic).

During startup, after the `EntityManagerFactory` is created, the **transaction manager object is created based on that type** (see [13 Transactional Part 2](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/13_Transactional_Part2_Notes.md): `JpaTransactionManager` is an implementation of `PlatformTransactionManager` and finds the factory from the bean factory).

Creating it manually (use case 1, one DB):

```java
@Bean
public JpaTransactionManager transactionManager(EntityManagerFactory entityManagerFactory) {
    return new JpaTransactionManager(entityManagerFactory);
}
```

Use case 2, one transaction across **multiple DBs** (JTA with Atomikos, XA data sources and two phase commit) is a separate topic.

---

*All the steps above happen during **application startup.** The steps below happen when an API gets invoked.*

### 3.4 EntityManager and the Persistence Context

**`EntityManager`** is an **interface in JPA** that provides methods to perform CRUD operations on entities:

| Method | Use |
|---|---|
| `persist()` | saving |
| `merge()` | updating |
| `find()` | fetching |
| `remove()` | deleting |
| `createQuery()` | executing JPQL queries |

The `EntityManager` interface is implemented by JPA vendors like Hibernate. `EntityManagerFactory` creates the object.

**`PersistenceContext`:**

- Consider it a **first level cache.**
- For **each `EntityManager`, a `PersistenceContext` object is created,** which holds the list of entities it is working on.
- It also **manages the life cycle of the entity.**

`EntityManager` insert/update/delete operations are **transaction bound:** it first checks whether a transaction is open, and **if not, it throws an exception.** (READ operations are not transaction bound.)

```java
@Service
public class UserDetailsService {

    @Autowired
    private UserDetailsRepository userDetailsRepository;

    public void saveUser(UserDetails user) {
        userDetailsRepository.save(user);
    }

    public List<UserDetails> getAllUsers() {
        return userDetailsRepository.findAll();
    }
}
```

This works without us writing `@Transactional` because **internally all the insert, update and delete methods of `JpaRepository` are annotated with `@Transactional`** (`SimpleJpaRepository.save`), so Spring takes care of it:

```java
@Transactional
public <S extends T> S save(S entity) {
    Assert.notNull(entity, "Entity must not be null");
    if (this.entityInformation.isNew(entity)) {
        this.entityManager.persist(entity);
        return entity;
    } else {
        return this.entityManager.merge(entity);
    }
}
```

`save` is `persist` for a new entity (no id yet) and `merge` otherwise.

**What if we call the `EntityManager`'s `persist` directly instead of the repository?**

```java
@Service
public class UserDetailsService {

    @PersistenceContext
    EntityManager entityManager;

    public void saveUser(UserDetails user) {
        entityManager.persist(user);
    }
}
```

It fails: `jakarta.persistence.TransactionRequiredException: No EntityManager with actual transaction available for current thread - cannot reliably process 'persist' call` (verified).

If we add `@Transactional`, it works fine:

```java
@Service
public class UserDetailsService {

    @PersistenceContext
    EntityManager entityManager;

    @Transactional
    public void saveUser(UserDetails user) {
        entityManager.persist(user);
    }
}
```

## 4. Life cycle of an entity in the persistence context

![Entity life cycle](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/23_JPA_Part2_Setup_and_Architecture_Notes-02.png)

| State | Meaning | How it gets there |
|---|---|---|
| **New (Transient)** | a plain Java object, `new UserEntity()`, unknown to JPA | `new` |
| **Managed (Persistent)** | inside the persistence context: JPA tracks changes and writes them on `flush()` / commit | `persist()`, or loaded by `find()`, `get()`, a query |
| **Detached** | was managed, but the context no longer tracks it | `detach(entity)`, `close()` of the EntityManager |
| **Removed** | scheduled for deletion; the row is deleted on `flush()` | `remove()` |

Transitions: `New --persist()--> Managed`; `Managed --detach()/close()--> Detached`; `Detached --merge()--> Managed` (it returns a **managed copy**); `Managed --remove()--> Removed`; `Removed --persist()--> Managed`; `Managed <--> DB` through `flush()` (write) and `find()` / query (read).

(Verified: `contains()` was false for a new entity, true after `persist`, false after `detach`, `merge` returned a different managed object, and false again after `remove`.)

**Dirty checking:** a managed entity is **tracked automatically.** If you change a field of a managed entity inside a transaction, Hibernate issues the `UPDATE` at flush time without any `save()` call.

**In simple words:** JPA keeps a shopping basket per conversation (the persistence context). Objects in the basket (managed) are watched, and any change is written to the DB when the conversation commits. Objects outside the basket are just objects.

---

<!-- nav -->
⬅ [22 Spring Boot – JPA, Part 1: JDBC and JdbcTemplate](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/22_JPA_Part1_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [24 Spring Boot – JPA, Part 3: First Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/24_JPA_Part3_First_Level_Cache_Notes.md) ➡
<!-- nav -->
