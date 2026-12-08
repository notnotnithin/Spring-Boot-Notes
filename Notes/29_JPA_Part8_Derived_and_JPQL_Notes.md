# Spring Boot – JPA, Part 8: Derived Queries, JPQL, N+1 Problem (Spring Boot #29)

<!-- nav -->
⬅ [28 Spring Boot – JPA, Part 7: One-to-Many, Many-to-One and Many-to-Many](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/28_JPA_Part7_One_to_Many_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [30 Spring Boot – JPA, Part 9: Native Queries and the Criteria API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/30_JPA_Part9_Native_and_Criteria_API_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1_WfPVCjo2xmaw0ZKhdzEKMfWM9eKdQ30/view?usp=drive_link (typed notes), handwritten notes https://drive.google.com/file/d/1iZW9GWDyQH_64vq3syuWkkx7xtBkFkmZ/view?usp=drive_link (covering JPA Parts 6 to 10). Everything in this note was run on Spring Boot 3.5 with H2 and behaved as described (query counts were measured with Hibernate statistics).

Till now our repository looks like this and the service only uses the methods that JPA already gives (`save`, `findById`):

```java
@Repository
public interface UserDetailsRepository extends JpaRepository<UserDetails, Long> {
}
```

For anything else (find by name, by phone, joins) we have: **derived queries, JPQL, native queries, the Criteria API and the Specification API.** This part covers the first two.

## 1. Derived queries

- Spring Data **automatically generates the query from the method name.** You must follow a **specific naming convention.**
- Derived queries are used for **GET / REMOVE** operations, **not for INSERT / UPDATE.** Insert and update are supported through `save()`.
- The method name is parsed by Spring Data's `PartTree` class.

Entity used:

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;

    @Column(name = "user_name")
    private String name;

    private String phone;

    // getters and setters
}
```

![Method name anatomy](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/29_JPA_Part8_Derived_and_JPQL_Notes-01.png)

```java
@Repository
public interface UserDetailsRepository extends JpaRepository<UserDetails, Long> {

    List<UserDetails> findUserDetailsByName(String userName);
}
```

It translates to `SELECT ... FROM user_details WHERE user_name = ?`. Note the method name uses the **entity field name** (`name`), not the column name (`user_name`).

### Keywords

| Use case | Method | Becomes |
|---|---|---|
| **And** | `List<UserDetails> findUserDetailsByNameAndPhone(String userName, String phone)` | `WHERE name = ? AND phone = ?` |
| **Or** (mixed) | `List<UserDetails> findUserDetailsByNameAndPhoneOrUserId(String userName, String phone, Long id)` | `WHERE (name = ? AND phone = ?) OR user_id = ?` (AND binds tighter than OR) |
| **In** | `List<UserDetails> findUserDetailsByNameIsIn(List<String> userName)` | `WHERE name IN (...)` |
| **Like** | `List<UserDetails> findUserDetailsByNameLike(String userName)` | `WHERE name LIKE ?` (you pass the `%` yourself) |
| **StartingWith** | `findUserDetailsByNameStartingWith(String userName)` | `WHERE name LIKE 'x%'` |

Comparison keywords come from `Part.java`: `Is`, `Equals`, `Not`, `LessThan`, `GreaterThan`, `Between`, `Containing`, `EndingWith`, `IsNull`, `OrderBy...Desc`, `True`, `False`, `IgnoreCase` and so on.

### Delete

```java
@Transactional
void deleteByName(String userName);
```

Need to add the **`@Transactional`** annotation (deletes are write operations). A derived delete first loads the entities and then deletes them one by one (so cascades and callbacks work).

### Pagination and sorting in derived queries

JPA (Spring Data) provides **2 interfaces** to support them: **`Pageable`** (pagination, optionally with sorting) and **`Sort`.**

```java
@Repository
public interface UserDetailsRepository extends JpaRepository<UserDetails, Long> {

    List<UserDetails> findUserDetailsByNameStartingWith(String userName, Pageable page);
}

@Service
public class UserDetailsService {

    @Autowired
    UserDetailsRepository userDetailsRepository;

    public List<UserDetails> findByNameDerived(String name) {
        Pageable pageable = PageRequest.of(0, 5);          // page 0, 5 records per page
        return userDetailsRepository.findUserDetailsByNameStartingWith(name, pageable);
    }
}
```

If we need **more information about the pages,** use **`Page`** as the return type:

```java
Page<UserDetails> findUserDetailsByNameStartingWith(String userName, Pageable page);

public List<UserDetails> findByNameDerived(String name) {

    Pageable pageable = PageRequest.of(0, 5);              // page 0, 5 records per page

    Page<UserDetails> userDetailsPage =
            userDetailsRepository.findUserDetailsByNameStartingWith(name, pageable);

    List<UserDetails> userDetailsList = userDetailsPage.getContent();

    System.out.println("total pages: " + userDetailsPage.getTotalPages());
    System.out.println("is first page: " + userDetailsPage.isFirst());
    System.out.println("is last page: " + userDetailsPage.isLast());

    return userDetailsList;
}
```

`PageRequest.of(1, 5)` asks for the **second page** (page numbers start at 0). (Verified: with 6 matching users and page size 4, page 1 returned the last 2 users with `totalPages = 2`, `isFirst = false`, `isLast = true`.) A `Page` return type runs an extra `count` query to compute the totals; `Slice` or `List` avoid it.

**Pagination with sorting:**

```java
Pageable pageable = PageRequest.of(0, 5, Sort.by("name").descending());   // page 0, 5 per page, name desc
Page<UserDetails> page = userDetailsRepository.findUserDetailsByNameStartingWith(name, pageable);
```

**Only sorting:**

```java
List<UserDetails> findUserDetailsByNameStartingWith(String userName, Sort sort);

return userDetailsRepository.findUserDetailsByNameStartingWith(name, Sort.by("name").descending());
```

`Sort.by` accepts **multiple fields.** With several fields the sorting is applied in order: first by the first field, and if there are duplicates the second field is used, and so on:

```java
Sort.by("name", "phone").ascending()
```

For **different sort directions per field:**

```java
Sort sort = Sort.by(
        Sort.Order.asc("name"),
        Sort.Order.desc("phone")
);
return userDetailsRepository.findUserDetailsByNameStartingWith(name, sort);
```

## 2. JPQL

Queries that are a little complex and cannot be handled by a derived query: use **JPQL (Java Persistence Query Language).**

- **Similar to SQL, but works on entity objects** instead of directly on the database.
- It is **database independent.**
- It works with the **entity name and its fields,** not table or column names.

```java
@Query("SELECT u FROM UserDetails u WHERE u.name = :userFirstName")
List<UserDetails> findByUserName(@Param("userFirstName") String userName);
```

| Piece | Meaning |
|---|---|
| `u` | the **entity alias**; selecting `u` returns all the fields |
| `UserDetails` | an **entity**, not a table name |
| `u.name` | an **entity field name**, not a column name |
| `:userFirstName` | a **named parameter**, bound to the method parameter with `@Param("userFirstName")` |
| return type | no strict rule: `List<...>` or a single object. But if more than one row comes back and the return type is a single object, JPQL throws an exception |

### JPQL with a JOIN: `@OneToOne`

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;

    @Column(name = "user_name")
    private String name;
    private String phone;

    @OneToOne(cascade = CascadeType.ALL)
    @JoinColumn(name = "user_address")
    private UserAddress userAddress;
}

@Repository
public interface UserDetailsRepository extends JpaRepository<UserDetails, Long> {

    /* we do not need to write "ON": JPA adds it from the mapping */
    @Query("SELECT ud FROM UserDetails ud JOIN ud.userAddress ad WHERE ud.name = :userFirstName")
    List<UserDetails> findUserDetailsWithAddress(@Param("userFirstName") String userName);
}
```

**Selecting some fields only** returns `Object[]`:

```java
@Query("SELECT ud.name, ad.country FROM UserDetails ud JOIN ud.userAddress ad WHERE ud.name = :userFirstName")
List<Object[]> findUserDetailsWithAddress(@Param("userFirstName") String userName);

public class UserDTO {

    String userName;
    String country;

    public UserDTO(String userName, String country) {
        this.userName = userName;
        this.country = country;
    }
}

public List<UserDTO> findByNameDerived(String name) {
    List<Object[]> dbOutput = userDetailsRepository.findUserDetailsWithAddress(name);
    List<UserDTO> output = new ArrayList<>();

    for (Object[] val : dbOutput) {
        String userName = (String) val[0];
        String country = (String) val[1];
        output.add(new UserDTO(userName, country));
    }
    return output;
}
```

If we **do not want `Object[]`,** return a **custom DTO directly** with the constructor expression:

```java
@Query("SELECT new com.conceptandcoding.learningspringboot.jpa.DTO.UserDTO(ud.name, ad.country) " +
       "FROM UserDetails ud JOIN ud.userAddress ad WHERE ud.name = :userFirstName")
List<UserDTO> findUserDetailsWithAddress(@Param("userFirstName") String userName);
```

(Verified: it returned `UserDTO[userName=..., ...]`. With a Java `record` as the DTO it works the same. Spring Data also supports interface and class based **projections** without a query.)

### JPQL with a JOIN: `@OneToMany`

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;

    @Column(name = "user_name")
    private String name;
    private String phone;

    @OneToMany(cascade = CascadeType.ALL)
    @JoinColumn(name = "user_id")            // FK in the user_address table
    private List<UserAddress> userAddressList = new ArrayList<>();
}

@Query("SELECT ud FROM UserDetails ud JOIN ud.userAddressList ad WHERE ud.name = :userFirstName")
List<UserDetails> findUserDetailsWithAddress(@Param("userFirstName") String userName);
```

## 3. The N+1 problem and its solutions

![N+1](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/29_JPA_Part8_Derived_and_JPQL_Notes-02.png)

**Problem:** say 1 user can have many addresses, and our query can fetch **more than 1 user.** For **N** users:

- **1 query** to fetch all the users,
- then **for each user** the addresses are fetched lazily, so for N users, **N more queries:**

**Total number of queries = N + 1.** We need a way so that **only 1 query** (or very few) is fired.

(Verified: for 6 users the log showed **7 statements.**)

**Can `EAGER` initialisation avoid it? No.** EAGER does not help when the query fetches **multiple parent rows that each have multiple children.** With `findById(id)` (1 parent, many children) JPA can draft a single join query. But for a query returning many parents, it first fetches all the parents in 1 query and then, for each parent, fetches all its children: still N + 1.

### Solution 1: `JOIN FETCH` (JPQL)

```java
@Query("SELECT ud FROM UserDetails ud JOIN FETCH ud.userAddressList ad WHERE ud.name = :userFirstName")
List<UserDetails> findUserDetailsWithAddress(@Param("userFirstName") String userName);
```

**One query** loads parents and children together (verified: 1 statement). Add `DISTINCT` (`SELECT DISTINCT ud ...`) on older Hibernate versions, because the join repeats the parent once per child.

### Solution 2: `@BatchSize(size = 10)`

It **will not make only 1 query, but it reduces them:** the children are loaded in **batches** (`WHERE user_id IN (?, ?, ... up to 10)`), so for N users it is about `N / 10 + 1` queries.

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;

    @Column(name = "user_name")
    private String name;
    private String phone;

    @OneToMany(cascade = CascadeType.ALL, fetch = FetchType.EAGER)
    @BatchSize(size = 10)
    @JoinColumn(name = "user_id")            // FK in the user_address table
    private List<UserAddress> userAddressList;
}
```

### Solution 3: `@EntityGraph(attributePaths = "userAddressList")`

Used **over a method** (helpful for derived methods). It tells JPA to **fetch all the entries of `UserAddress` along with the user details:**

```java
@EntityGraph(attributePaths = "userAddressList")
List<UserDetails> findUsersBy();
```

(Verified: 1 statement.)

| Solution | Queries | Where |
|---|---|---|
| `JOIN FETCH` | 1 | in the JPQL |
| `@EntityGraph` | 1 | on any repository method (also derived ones) |
| `@BatchSize` | about N/size + 1 | on the mapping, global for the association |
| plain lazy / eager | N + 1 | |

### Joining many tables

It is almost the same as SQL. Table A has a one-to-many with B, and B has a one-to-many with C:

```java
@Query("SELECT a FROM A a JOIN a.bList b JOIN b.cList c WHERE c.someProperty = :someValue")
List<A> findAWithBAndC(@Param("someValue") String someValue);
```

## 4. `@Modifying` queries

When `@Query` is used, by default JPA expects a **SELECT.** If we use **DELETE, INSERT or UPDATE** with `@Query`, JPA throws an error. **`@Modifying`** tells JPA to expect a DELETE / UPDATE query. Because we change the DB we also need **`@Transactional`.**

```java
@Modifying
@Transactional
@Query("DELETE FROM UserDetails ud WHERE ud.name = :userFirstName")
void deleteByUserName(@Param("userFirstName") String userName);
```

### Flush and clear

- **flush:** pushes the persistence context changes to the DB but keeps the values in the persistence context.
- **clear:** purges the persistence context, so the next read needs a fresh DB call.

A bulk JPQL `DELETE` goes **straight to the DB** and does **not** update the persistence context (first level cache). So in the same transaction:

```java
@Modifying
@Query("DELETE FROM UserDetails ud WHERE ud.name = :userFirstName")
void deleteByUserName(@Param("userFirstName") String userName);

@Transactional
public void deleteByUserName(String name) {
    userDetailsRepository.findById(1L).get();                        // entity is now in the persistence context
    userDetailsRepository.deleteByUserName(name);                    // rows deleted in the DB
    Optional<UserDetails> output = userDetailsRepository.findById(1L);
    System.out.println("output present: " + output.isPresent());     // true: stale, served from the first level cache
}
```

Using flush and clear:

```java
@Modifying(flushAutomatically = true, clearAutomatically = true)
@Query("DELETE FROM UserDetails ud WHERE ud.name = :userFirstName")
void deleteByUserName(@Param("userFirstName") String userName);
```

Now the same service code prints `output present: false` (verified for both cases). `flushAutomatically` flushes pending changes **before** the query; `clearAutomatically` clears the persistence context **after** it.

## 5. Pagination and sorting in JPQL

Same as in derived queries: add a `Pageable` (or `Sort`) parameter.

```java
@Query("SELECT ud FROM UserDetails ud WHERE ud.name = :userFirstName")
List<UserDetails> findUserDetails(@Param("userFirstName") String userName, Pageable pageable);

public List<UserDetails> findByUserName(String name) {
    Pageable page = PageRequest.of(1, 5);       // pageNumber 1, pageSize 5
    return userDetailsRepository.findUserDetails(name, page);
}
```

## 6. `@NamedQuery`

We can **name** our query so that we can reuse it:

```java
@Table(name = "user_details")
@Entity
@NamedQuery(
    name = "UserDetails.findByUserName",          // the video names it just "findByUserName"
    query = "SELECT u FROM UserDetails u WHERE u.name = :userFirstName"
)
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;

    @Column(name = "user_name")
    private String name;
    private String phone;

    @OneToOne(cascade = CascadeType.ALL)
    private UserAddress userAddress;
}
```

Spring Data binds a repository method to a named query called `<EntityName>.<methodName>` automatically (here a repository method `findByUserName` would use `UserDetails.findByUserName`), or you can call it directly through the `EntityManager`: `em.createNamedQuery("UserDetails.findByUserName", UserDetails.class).setParameter("userFirstName", name).getResultList()` (verified). Named queries are validated at startup, so a typo fails fast.

## 7. Summary

| Need | Use |
|---|---|
| simple filters (by fields, and/or, in, like, order, page) | **derived query** (method name) |
| joins, custom select, DTO, update/delete in bulk | **JPQL** with `@Query` |
| fix lazy collection N+1 | `JOIN FETCH`, `@EntityGraph`, `@BatchSize` |
| `@Query` with DELETE/UPDATE | `@Modifying` + `@Transactional` (+ `clearAutomatically`) |
| page and sort | `Pageable`, `Sort` parameters, `Page<T>` for totals |

**In simple words:** a derived query is "write the method name and Spring writes the SQL". JPQL is "write a SQL-looking query using class and field names". The N+1 trap is asking for the children one parent at a time: tell JPA to fetch them together with `JOIN FETCH` or `@EntityGraph`.

---

<!-- nav -->
⬅ [28 Spring Boot – JPA, Part 7: One-to-Many, Many-to-One and Many-to-Many](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/28_JPA_Part7_One_to_Many_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [30 Spring Boot – JPA, Part 9: Native Queries and the Criteria API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/30_JPA_Part9_Native_and_Criteria_API_Notes.md) ➡
<!-- nav -->
