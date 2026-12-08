# Spring Boot – JPA, Part 9: Native Queries and the Criteria API (Spring Boot #30)

<!-- nav -->
⬅ [29 Spring Boot – JPA, Part 8: Derived Queries, JPQL, N+1 Problem](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/29_JPA_Part8_Derived_and_JPQL_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [31 Spring Boot – JPA, Part 10: Specification API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/31_JPA_Part10_Specification_API_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1mijhERCBLoUFFHfz_ZS1-o2t1EU7qCIo/view?usp=drive_link (main; this single file is titled "JPA Part 9 & 10 (Specification and Criteria API)" and is the source for both this note and [31 Specification API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/31_JPA_Part10_Specification_API_Notes.md)), plus the handwritten notes https://drive.google.com/file/d/1iZW9GWDyQH_64vq3syuWkkx7xtBkFkmZ/view?usp=drive_link (covering JPA Parts 6 to 10). The queries below were run on Spring Boot 3.5 with H2.

## 1. Native queries

**Plain SQL queries.** They **interact directly with the database,** so if the DB changes in future, the code has to change too. **No caching, lazy loading or entity life cycle management** happens for the raw result.

**When to use native queries over JPQL:**

- **More complex queries,** including database specific features like **JSONB, LATERAL JOIN.**
- When you need to **fetch non-entity results** or join tables **without any entity relationship.**
- **Query efficiency,** like bulk operations.

```java
@Repository
public interface UserDetailsRepository extends JpaRepository<UserDetails, Long> {

    @Query(value = "SELECT * FROM user_details WHERE user_name = :userFirstName", nativeQuery = true)
    List<UserDetails> getUserDetailsByNameNativeQuery(@Param("userFirstName") String userName);
}
```

When **all the fields (`*`)** of the table are returned, JPA internally does the mapping between the DB columns and the entity fields (verified).

### Partial fields: JPA does not map them to the entity by default

```java
@Query(value = "SELECT user_name, phone FROM user_details WHERE user_name = :userFirstName", nativeQuery = true)
List<UserDetails> getUserDetailsByNameNativeQuery(@Param("userFirstName") String userName);
```

When the native query returns **only some columns,** JPA cannot build a `UserDetails` from it (the other columns are missing). We need to **tell JPA how to do the mapping.**

**1st way: `@NamedNativeQuery` + `@SqlResultSetMapping`**

```java
@Table(name = "user_details")
@Entity
@NamedNativeQuery(
    name = "UserDetails.getUserDetailsByName",
    query = "SELECT user_name, phone FROM user_details WHERE user_name = :userFirstName",
    resultSetMapping = "UserDTOMapping"
)
@SqlResultSetMapping(
    name = "UserDTOMapping",
    classes = @ConstructorResult(
        targetClass = UserDTO.class,
        columns = {
            @ColumnResult(name = "user_name", type = String.class),
            @ColumnResult(name = "phone", type = String.class)
        }
    )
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

public class UserDTO {

    String userName;
    String phone;

    public UserDTO(String userName, String phone) {
        this.userName = userName;
        this.phone = phone;
    }
}

@Repository
public interface UserDetailsRepository extends JpaRepository<UserDetails, Long> {

    @Query(name = "UserDetails.getUserDetailsByName", nativeQuery = true)
    List<UserDTO> getUserDetailsByNameNativeQuery(@Param("userFirstName") String userName);
}
```

**2nd way: manual mapping from `Object[]`**

```java
@Query(value = "SELECT user_name, phone FROM user_details WHERE user_name = :userFirstName", nativeQuery = true)
List<Object[]> getUserDetailsByNameNativeQuery(@Param("userFirstName") String userName);

public List<UserDTO> getUserDetailsByNameNativeQuery(String name) {
    List<Object[]> results = userDetailsRepository.getUserDetailsByNameNativeQuery(name);
    return results.stream()
            .map(obj -> new UserDTO((String) obj[0], (String) obj[1]))
            .collect(Collectors.toList());
}
```

(Verified: the native query with two columns came back as `[user_name, phone]` arrays. A cleaner alternative is a Spring Data **interface projection** with getters for those columns, or `List<Map<String,Object>>`.)

### Dynamic native query

When the filters vary at run time, build the SQL with a `StringBuilder` and bind the parameters positionally:

```java
@Service
public class UserDetailsService {

    @PersistenceContext
    private EntityManager entityManager;

    public List<UserDTO> getUserDetailsByNameNativeQuery(String userName) {

        StringBuilder queryBuilder = new StringBuilder(
                "SELECT ud.user_name AS user_name, ud.phone AS phone, ua.city AS city ");
        queryBuilder.append("FROM user_details ud ");
        queryBuilder.append("JOIN user_address ua ON ud.user_address_id = ua.id ");
        queryBuilder.append("WHERE 1=1 ");

        List<Object> parameters = new ArrayList<>();

        // dynamically add conditions
        if (userName != null && !userName.isEmpty()) {
            queryBuilder.append("AND ud.user_name = ? ");
            parameters.add(userName);
        }
        /*
          SELECT ud.user_name AS user_name, ud.phone AS phone, ua.city AS city
          FROM user_details ud JOIN user_address ua ON ud.user_address_id = ua.id
          WHERE 1=1 AND ud.user_name = ?
        */

        // create the native query
        Query nativeQuery = entityManager.createNativeQuery(queryBuilder.toString());

        // set the parameters for the query
        for (int i = 0; i < parameters.size(); i++) {
            nativeQuery.setParameter(i + 1, parameters.get(i));
        }

        // execute and get results
        List<Object[]> result = nativeQuery.getResultList();

        // map the result to UserDTO
        return UserDTO.mapResultToDTO(result);
    }
}
```

Always **bind parameters (`?`)**, never concatenate user input into the SQL string (SQL injection).

### Pagination and sorting in native SQL

**1st way: add them to the SQL yourself**

```java
// sorting
queryBuilder.append("ORDER BY ").append("ud.user_name").append(" DESC");

// pagination
int size = 5;
int page = 0;
queryBuilder.append(" LIMIT ? OFFSET ? ");
parameters.add(size);
parameters.add(page * size);
```

(`LIMIT / OFFSET` is MySQL / PostgreSQL / H2 syntax; other databases differ, which is the price of native SQL.)

**2nd way: pass a `Pageable`** (Spring Data adds the paging for you):

```java
@Query(value = "SELECT * FROM user_details ud WHERE ud.user_name = :userName", nativeQuery = true)
List<UserDetails> getUserDetailsByNameNativeQuery(@Param("userName") String userName, Pageable pageable);

public List<UserDetails> getUserDetailsByNameNativeQuery(String name) {
    Pageable pageableObj = PageRequest.of(0, 5, Sort.by("phone").descending());
    return userDetailsRepository.getUserDetailsByNameNativeQuery(name, pageableObj);
}
```

(The `Sort` property in a native query refers to a **column name,** not an entity field. When returning a `Page` from a native query, supply a `countQuery` too.)

## 2. Criteria API

Native SQL queries support dynamic query building, but they are **database dependent** and do not use the JPA abstraction. That is why the **JPA Criteria API** exists: it lets you **build dynamic, type safe queries without writing raw SQL.**

### The hierarchy of objects

![Criteria objects](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/30_JPA_Part9_Native_and_Criteria_API_Notes-01.png)

| Object | Role |
|---|---|
| `CriteriaBuilder` | the factory: `entityManager.getCriteriaBuilder()`; builds predicates and queries |
| `CriteriaQuery<T>` | the query; `T` says **what each result row looks like** |
| `Root<Entity>` | the **FROM** clause (the entity we query) |
| `select(...)` / `multiselect(...)` | the **SELECT** clause |
| `Predicate` | the **WHERE** conditions |
| `TypedQuery<T>` | the executable query made by `entityManager.createQuery(criteriaQuery)` |

### First example

```java
@GetMapping("/user/{phone}")
public List<UserDetails> getUserDetailsByPhoneCriteriaAPI(@PathVariable Long phone) {
    return userDetailsService.getUserDetailsByPhoneCriteriaAPI(phone);
}
```

```java
@Service
public class UserDetailsService {

    @Autowired
    UserDetailsRepository userDetailsRepository;

    @PersistenceContext
    private EntityManager entityManager;

    public List<UserDetails> getUserDetailsByPhoneCriteriaAPI(Long phoneNo) {

        CriteriaBuilder cb = entityManager.getCriteriaBuilder();

        CriteriaQuery<UserDetails> crQuery = cb.createQuery(UserDetails.class);   // each row is a UserDetails

        Root<UserDetails> user = crQuery.from(UserDetails.class);                 // FROM clause

        crQuery.select(user);                                                     // SELECT *

        Predicate predicate = cb.equal(user.get("phone"), phoneNo);               // WHERE clause
        crQuery.where(predicate);

        TypedQuery<UserDetails> query = entityManager.createQuery(crQuery);
        List<UserDetails> output = query.getResultList();

        return output;
    }
}
```

The entity:

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;

    @Column(name = "user_name")
    private String name;
    private Long phone;

    // getters and setters
}
```

`user.get("phone")` takes the **entity field name** (strings are not checked at compile time; the JPA static metamodel `UserDetails_.phone` makes it fully type safe).

### Operators

**Comparison:**

| Method | Description | Equivalent SQL |
|---|---|---|
| `cb.equal(user.get("phone"), 123)` | equal | `WHERE phone = 123` |
| `cb.notEqual(user.get("phone"), 123)` | not equal | `WHERE phone <> 123` |
| `cb.gt(user.get("phone"), 123)` | greater than | `WHERE phone > 123` |
| `cb.ge(user.get("phone"), 123)` | greater than or equal | `WHERE phone >= 123` |
| `cb.lt(user.get("phone"), 123)` | less than | `WHERE phone < 123` |
| `cb.le(user.get("phone"), 123)` | less than or equal | `WHERE phone <= 123` |

(`gt`, `ge`, `lt`, `le` are for numbers; for any `Comparable` such as dates or strings use `cb.greaterThan(...)` and friends.)

**Logical:**

| Method | Description | Equivalent SQL |
|---|---|---|
| `cb.and(predicate1, predicate2)` | combine with and | `WHERE condition1 AND condition2` |
| `cb.or(predicate1, predicate2)` | combine with or | `WHERE condition1 OR condition2` |
| `cb.not(predicate1)` | negate | `WHERE NOT condition1` |

**Strings:**

| Method | Description | Equivalent SQL |
|---|---|---|
| `cb.like(user.get("name"), "S%")` | name starts with S | `WHERE name LIKE 'S%'` |
| `cb.notLike(user.get("name"), "S%")` | name does not start with S | `WHERE name NOT LIKE 'S%'` |

**Collections:**

| Method | Description | Equivalent SQL |
|---|---|---|
| `cb.in(user.get("phone")).value(11).value(7)` | phone number is in the list | `WHERE phone IN (11, 7)` |
| `cb.not(user.get("phone").in(11, 7))` | phone number is not in the list | `WHERE phone NOT IN (11, 7)` |

### Selecting multiple fields

```java
public List<UserDTO> getUserDetailsByPhoneCriteriaAPI(Long phoneNo) {

    CriteriaBuilder cb = entityManager.getCriteriaBuilder();

    CriteriaQuery<Object[]> crQuery = cb.createQuery(Object[].class);       // each row is an Object[]

    Root<UserDetails> user = crQuery.from(UserDetails.class);               // FROM clause

    crQuery.multiselect(user.get("name"), user.get("phone"));               // select multiple fields

    Predicate predicate1 = cb.equal(user.get("phone"), phoneNo);            // WHERE clause
    crQuery.where(predicate1);

    TypedQuery<Object[]> query = entityManager.createQuery(crQuery);
    List<Object[]> results = query.getResultList();

    // processing results
    List<UserDTO> output = new ArrayList<>();
    for (Object[] row : results) {
        String name = (String) row[0];
        Long phone = (Long) row[1];
        output.add(new UserDTO(name, phone));
    }
    return output;
}
```

### Join

```java
CriteriaBuilder cb = entityManager.getCriteriaBuilder();
CriteriaQuery<Object[]> crQuery = cb.createQuery(Object[].class);

Root<UserDetails> user = crQuery.from(UserDetails.class);                          // FROM clause
Join<UserDetails, UserAddress> address = user.join("userAddress", JoinType.INNER);

crQuery.multiselect(user.get("name"), address.get("city"));                        // fields of both tables

Predicate predicate1 = cb.equal(user.get("phone"), phoneNo);
crQuery.where(predicate1);

TypedQuery<Object[]> query = entityManager.createQuery(crQuery);
List<Object[]> results = query.getResultList();

List<UserDTO> output = new ArrayList<>();
for (Object[] row : results) {
    String name = (String) row[0];
    String city = (String) row[1];
    output.add(new UserDTO(name, city));
}
return output;
```

(Verified on a join: it returned `[name, city]` pairs.)

### Pagination and sorting

```java
public List<UserDetails> getUserDetailsByPhoneCriteriaAPI(Long phoneNo) {

    CriteriaBuilder cb = entityManager.getCriteriaBuilder();
    CriteriaQuery<UserDetails> crQuery = cb.createQuery(UserDetails.class);
    Root<UserDetails> user = crQuery.from(UserDetails.class);

    crQuery.select(user);                                          // all columns

    Predicate predicate1 = cb.equal(user.get("phone"), phoneNo);   // WHERE clause
    crQuery.where(predicate1);

    // sorting
    crQuery.orderBy(cb.desc(user.get("name")));                    // ORDER BY name DESC

    TypedQuery<UserDetails> query = entityManager.createQuery(crQuery);
    query.setFirstResult(0);       // offset (page number * page size)
    query.setMaxResults(5);        // page size

    List<UserDetails> results = query.getResultList();
    return results;
}
```

(Verified: a criteria query with `and(greaterThan, like)`, `orderBy desc` and `setMaxResults(5)` returned the expected rows in descending order.)

## 3. Choosing between the query styles

| | Derived | JPQL | Native | Criteria API |
|---|---|---|---|---|
| Written as | method name | string on entities | SQL string | Java objects |
| DB independent | yes | yes | **no** | yes |
| Dynamic filters | no | awkward | string building | **natural** |
| Compile time safety | method names checked at startup | checked at startup | no | partly (fully with the metamodel) |
| Best for | simple lookups | joins, DTOs, bulk | DB specific features, reporting | **optional filters** (search screens) |

Next: the problem of **repeating predicates** in the Criteria API, solved by the [Specification API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/31_JPA_Part10_Specification_API_Notes.md).

**In simple words:** a native query is raw SQL (powerful, tied to one DB). The Criteria API builds the query with Java method calls, so you can add the `WHERE` conditions only when the user actually filled in that filter, with no string gluing.

---

<!-- nav -->
⬅ [29 Spring Boot – JPA, Part 8: Derived Queries, JPQL, N+1 Problem](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/29_JPA_Part8_Derived_and_JPQL_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [31 Spring Boot – JPA, Part 10: Specification API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/31_JPA_Part10_Specification_API_Notes.md) ➡
<!-- nav -->
