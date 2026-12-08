# Spring Boot – JPA, Part 3: First Level Cache (Spring Boot #24)

<!-- nav -->
⬅ [23 Spring Boot – JPA, Part 2: Setup and JPA Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/23_JPA_Part2_Setup_and_Architecture_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [25 Spring Boot – JPA, Part 4: Second Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/25_JPA_Part4_Second_Level_Cache_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1u-sdAh3GYkuLtwIzcNAVFfudqxUhZrTB/view?usp=drive_link (typed notes), handwritten notes https://drive.google.com/file/d/1q3SnpHRPu3DWsiKS-T8DAhNJjYjaJTD1/view?usp=drive_link. The statement counts below were measured by running the code.

## 1. Setup used

```properties
# database connection
spring.datasource.url=jdbc:h2:mem:userDB
spring.datasource.driver-class-name=org.h2.Driver
spring.datasource.username=sa
spring.datasource.password=

# enable the H2 console and set the path
spring.h2.console.enabled=true
spring.h2.console.path=/h2-console

# show the SQL which Hibernate runs
spring.jpa.show-sql=true
spring.jpa.properties.hibernate.format_sql=true
```

```java
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String email;

    // constructors, getters and setters
}

@Repository
public interface UserDetailsRepository extends JpaRepository<UserDetails, Long> {
    /*
     - Internally uses the EntityManager API only, but it provides some predefined methods
       like findAll, deleteAll etc.
     - Also provides pagination and sorting capability.
     - Also @Transactional support on operations which need it (insert, modify, delete).
       Starts and closes the EntityManager resource, so no need to manage it.
    */
}

@Service
public class UserDetailsService {

    @Autowired
    UserDetailsRepository userDetailsRepository;

    public void saveUser(UserDetails user) {
        userDetailsRepository.save(user);
    }

    public UserDetails getUser(Long primaryKey) {
        return userDetailsRepository.findById(primaryKey).get();
    }
}
```

`userDetailsRepository.save(user)` creates an `EntityManager` internally.

On startup JPA creates a fresh DB table (with `ddl-auto` for an embedded DB).

## 2. The first level cache is tied to the `EntityManager`

**The persistence context scope is associated with the `EntityManager`.** Doing it by hand makes this visible:

```java
@Service
public class UserDetailsService {

    @Autowired
    EntityManagerFactory entityManagerFactory;

    public UserDetails saveUser(UserDetails user) {

        EntityManager entityManager = entityManagerFactory.createEntityManager();
        entityManager.getTransaction().begin();                     // session 1 created, transaction created

        entityManager.persist(user);
        entityManager.find(UserDetails.class, 1L);
        UserDetails output = entityManager.find(UserDetails.class, 1L);
        System.out.println("I am able to find the data, name is: " + output.getName());

        entityManager.getTransaction().commit();                    // transaction committed
        entityManager.close();                                      // session 1 closed

        EntityManager entityManager2 = entityManagerFactory.createEntityManager();
        entityManager2.getTransaction().begin();                    // session 2 created, transaction created

        entityManager2.find(UserDetails.class, 1L);
        UserDetails output2 = entityManager2.find(UserDetails.class, 1L);
        System.out.println("Session2: I am able to find the data, name is: " + output.getName());

        entityManager2.getTransaction().commit();
        entityManager2.close();                                     // session 2 closed

        return output2;
    }
}
```

![Two sessions](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/24_JPA_Part3_First_Level_Cache_Notes-01.png)

What the console shows:

- Session 1: the `INSERT` runs; the two `find` calls **do not hit the DB** (the entity is already in session 1's persistence context): **cache hits.**
- Session 2: the first `find` runs a **`SELECT`** (a different `EntityManager` has an empty cache), and the second `find` in the same session is a cache hit.

(Measured: two finds in one `EntityManager` = **1** SQL statement; one find each in two different `EntityManager`s = **2** statements.)

## 3. How many `EntityManager`s? One per HTTP request

`EntityManager` is created **for each HTTP request,** so different methods within the same HTTP request **share the same `EntityManager`.** This is done by Spring MVC's **Open Entity Manager In View** interceptor (`OpenEntityManagerInViewInterceptor`), which is applied by default in a web application (`spring.jpa.open-in-view` defaults to `true`, and Boot logs a warning about it at startup):

```java
// the interceptor's preHandle, simplified
EntityManagerFactory emf = obtainEntityManagerFactory();
if (TransactionSynchronizationManager.hasResource(emf)) {
    // do not modify the EntityManager: just mark the request accordingly
} else {
    logger.debug("Opening JPA EntityManager in OpenEntityManagerInViewInterceptor");
    EntityManager em = createEntityManager();
    EntityManagerHolder emHolder = new EntityManagerHolder(em);
    TransactionSynchronizationManager.bindResource(emf, emHolder);
    ...
}
```

It runs in the `DispatcherServlet` before the handler is invoked (`applyPreHandle`, then `ha.handle(...)`).

Example:

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    UserDetailsService userDetailsService;

    @GetMapping(path = "/test-jpa")
    public UserDetails getUser() {
        UserDetails userDetails1 = new UserDetails("xyx", "xyz@conceptandcoding.com");
        userDetailsService.saveUser(userDetails1);
        return userDetailsService.findByID(1L);
    }
}

@Service
public class UserDetailsService {

    @Autowired
    UserDetailsRepository userDetailsRepository;

    public void saveUser(UserDetails user) {
        userDetailsRepository.save(user);
    }

    public UserDetails findByID(Long primaryKey) {
        return userDetailsRepository.findById(primaryKey).get();
    }
}
```

**Internally both `save` and `findById` use the same `EntityManager`** (one HTTP request), so when `findByID` is invoked a **cache hit** happens: no `SELECT`.

A **second HTTP request** gets a **new `EntityManager`** and an empty first level cache, so it runs the `SELECT` again (this is what the next part, the second level cache, improves).

### Where the cache lives, and what it costs

| | First level cache (L1) |
|---|---|
| Scope | one `EntityManager` / persistence context (**one request** when open-in-view is on) |
| Enabled | **always**, cannot be turned off |
| Shared between users / requests | **no** |
| Holds | managed entities by (entity type + primary key) |
| Cleared by | `entityManager.clear()`, `detach`, `close()` |

**Memory warning:** in a long loop under one transaction, the persistence context keeps **every loaded entity** and the heap grows. Process in batches, with a transaction per batch.

**In simple words:** the first level cache is the notepad an `EntityManager` keeps during one conversation. Ask it for the same row twice and it answers from the notepad. When the conversation ends the notepad is thrown away, and the next conversation starts blank.

---

<!-- nav -->
⬅ [23 Spring Boot – JPA, Part 2: Setup and JPA Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/23_JPA_Part2_Setup_and_Architecture_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [25 Spring Boot – JPA, Part 4: Second Level Cache](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/25_JPA_Part4_Second_Level_Cache_Notes.md) ➡
<!-- nav -->
