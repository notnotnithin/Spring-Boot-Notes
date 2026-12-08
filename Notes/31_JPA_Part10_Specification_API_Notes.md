# Spring Boot – JPA, Part 10: Specification API (Spring Boot #31)

<!-- nav -->
⬅ [30 Spring Boot – JPA, Part 9: Native Queries and the Criteria API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/30_JPA_Part9_Native_and_Criteria_API_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [32 Spring Boot – Common Web Attacks: CSRF, XSS, CORS, SQL Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/32_Attacks_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1mijhERCBLoUFFHfz_ZS1-o2t1EU7qCIo/view?usp=drive_link (the same single Drive file as [30 Native and Criteria API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/30_JPA_Part9_Native_and_Criteria_API_Notes.md), titled "JPA Part 9 & 10 (Specification and Criteria API)"; the last third of it is this part), plus the handwritten notes https://drive.google.com/file/d/1iZW9GWDyQH_64vq3syuWkkx7xtBkFkmZ/view?usp=drive_link (covering JPA Parts 6 to 10). The Specification examples were run on Spring Boot 3.5 with H2.

The **Specification API** is built on top of the Criteria API ([30](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/30_JPA_Part9_Native_and_Criteria_API_Notes.md)). It solves two problems of the Criteria API.

## 1. Problem 1: code duplication

In the Criteria API it is possible that the **same filter (predicate) is used in multiple methods and classes,** so we repeat it every time:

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

        /*
          It is possible that the same Predicate is used in multiple methods,
          or even in different classes too
        */
        Predicate predicate = cb.equal(user.get("phone"), phoneNo);               // WHERE clause
        crQuery.where(predicate);

        TypedQuery<UserDetails> query = entityManager.createQuery(crQuery);
        return query.getResultList();
    }
}
```

### The Specification interface

Through the Specification API we put the predicate in **one reusable place:**

| Method | Description | Equivalent SQL |
|---|---|---|
| `toPredicate()` | **abstract method,** for which we provide the implementation | the `WHERE` clause piece |
| `and()` | `spec1.and(spec2)` | `WHERE cond1 AND cond2` |
| `or()` | `spec1.or(spec2)` | `WHERE cond1 OR cond2` |
| `not()` | `Specification.not(spec1)` | `WHERE NOT condition1` |

```java
public class UserSpecification {

    public static Specification<UserDetails> equalsPhone(Long phoneNo) {
        return (root, query, cb) -> {
            return cb.equal(root.get("phone"), phoneNo);
        };
    }
}
```

The lambda is the implementation of `toPredicate(root, query, cb)`. Used in the service:

```java
public List<UserDetails> getUserDetailsByPhoneSpecificationAPI(Long phoneNo) {

    CriteriaBuilder cb = entityManager.getCriteriaBuilder();

    CriteriaQuery<UserDetails> crQuery = cb.createQuery(UserDetails.class);   // each row is a UserDetails
    Root<UserDetails> userRoot = crQuery.from(UserDetails.class);             // FROM clause
    crQuery.select(userRoot);                                                 // all columns

    Specification<UserDetails> specification = UserSpecification.equalsPhone(phoneNo);
    Predicate predicate = specification.toPredicate(userRoot, crQuery, cb);
    crQuery.where(predicate);

    TypedQuery<UserDetails> query = entityManager.createQuery(crQuery);
    query.setFirstResult(0);       // offset
    query.setMaxResults(5);        // page size

    return query.getResultList();
}
```

The predicate logic is now reusable. But there is still a lot of **boilerplate.**

## 2. Problem 2: code boilerplate

Even after taking the filter logic out, there is so much boilerplate:

```java
public List<UserDetails> getUserDetailsByPhoneSpecificationAPI(Long phoneNo) {
    /* we have to manage an object of CriteriaBuilder */
    CriteriaBuilder cb = entityManager.getCriteriaBuilder();

    /* we have to manage a CriteriaQuery object */
    CriteriaQuery<UserDetails> crQuery = cb.createQuery(UserDetails.class);

    /* we have to manage the Root object */
    Root<UserDetails> userRoot = crQuery.from(UserDetails.class);          // FROM clause
    crQuery.select(userRoot);

    /* we have to manage the Predicate object */
    Specification<UserDetails> specification = UserSpecification.equalsPhone(phoneNo);
    Predicate predicate = specification.toPredicate(userRoot, crQuery, cb);
    crQuery.where(predicate);

    /* we have to execute the query */
    TypedQuery<UserDetails> query = entityManager.createQuery(crQuery);
    query.setFirstResult(0);
    query.setMaxResults(5);
    return query.getResultList();
}
```

All we should need to tell JPA is:

1. **From which table** we have to fetch the data, including joins,
2. **what columns,**
3. **the filtering in the `WHERE` clause.**

That's it. **JPA should take care of everything else:** object creation, query building and execution.

## 3. `JpaSpecificationExecutor`

Let the repository extend `JpaSpecificationExecutor<T>`. Its implementation does exactly that boilerplate for you:

```java
@Repository
public interface UserDetailsRepository
        extends JpaRepository<UserDetails, Long>, JpaSpecificationExecutor<UserDetails> {
}
```

The framework code (`SimpleJpaRepository`) is the same Criteria code we wrote by hand:

```java
@Override
public Page<T> findAll(@Nullable Specification<T> spec, Pageable pageable) {
    TypedQuery<T> query = getQuery(spec, pageable);
    return pageable.isUnpaged() ? new PageImpl<>(query.getResultList())
                                : readPage(query, getDomainClass(), pageable, spec);
}

protected <S extends T> TypedQuery<S> getQuery(@Nullable Specification<S> spec, Class<S> domainClass, Sort sort) {
    CriteriaBuilder builder = entityManager.getCriteriaBuilder();
    CriteriaQuery<S> query = builder.createQuery(domainClass);

    Root<S> root = applySpecificationToCriteria(spec, domainClass, query);
    query.select(root);

    if (sort.isSorted()) {
        query.orderBy(toOrders(sort, root, builder));
    }
    return applyRepositoryMethodMetadata(entityManager.createQuery(query));
}

private <S, U extends T> Root<U> applySpecificationToCriteria(@Nullable Specification<U> spec,
                                                              Class<U> domainClass, CriteriaQuery<S> query) {
    Assert.notNull(domainClass, "Domain class must not be null");
    Assert.notNull(query, "CriteriaQuery must not be null");

    Root<U> root = query.from(domainClass);
    if (spec == null) {
        return root;
    }
    CriteriaBuilder builder = entityManager.getCriteriaBuilder();
    Predicate predicate = spec.toPredicate(root, query, builder);
    if (predicate != null) {
        query.where(predicate);
    }
    return root;
}
```

`JpaSpecificationExecutor` gives `findAll(spec)`, `findAll(spec, Pageable)`, `findAll(spec, Sort)`, `findOne(spec)`, `count(spec)` and `exists(spec)`.

## 4. Composing specifications

![Composition](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/31_JPA_Part10_Specification_API_Notes-01.png)

```java
public class UserSpecification {

    public static Specification<UserDetails> equalsPhone(Long phoneNo) {
        return (root, query, cb) -> {
            return cb.equal(root.get("phone"), phoneNo);
        };
    }

    public static Specification<UserDetails> likeName(String name) {
        return (root, query, cb) -> {
            return cb.like(root.get("name"), "%" + name + "%");
        };
    }

    public static Specification<UserDetails> joinAddress() {
        return (root, query, cb) -> {
            Join<UserDetails, UserAddress> address = root.join("userAddress", JoinType.INNER);
            return null;        // a join only, no condition
        };
    }
}
```

```java
public List<UserDetails> getUserDetailsByPhoneSpecificationAPI() {

    Specification<UserDetails> result = Specification.where(UserSpecification.joinAddress())
            .and(UserSpecification.equalsPhone(123L))
            .and(UserSpecification.likeName("AA"));

    return userDetailsRepository.findAll(result);
}
```

Each small specification is one filter, and the caller **combines only the ones it needs** with `and`, `or` and `not` (verified: `where(phoneGt).and(nameLike)` returned the rows matching both, and `not(...).or(...)` combined as expected).

**Compare with the plain Criteria API** for the same query: that needs the builder, query, root, join, the predicates, `where`, and the execution written out every time:

```java
public List<UserDetails> getUserDetailsByPhoneCriteriaAPI(Long phoneNo) {

    CriteriaBuilder cb = entityManager.getCriteriaBuilder();
    CriteriaQuery<UserDetails> crQuery = cb.createQuery(UserDetails.class);
    Root<UserDetails> user = crQuery.from(UserDetails.class);
    Join<UserDetails, UserAddress> address = user.join("userAddress", JoinType.INNER);

    crQuery.select(user);

    Predicate predicate1 = cb.equal(user.get("phone"), 123);
    Predicate predicate2 = cb.equal(user.get("name"), "%AA%");   // ... and so on
    crQuery.where(cb.and(predicate1, predicate2));
    ...
}
```

**Compared to the Criteria API, the Specification API is cleaner and has reusable code.**

A tip for **optional filters** (search screens): build the specification dynamically and skip what the user left empty:

```java
Specification<UserDetails> spec = Specification.where(null);
if (phone != null) spec = spec.and(UserSpecification.equalsPhone(phone));
if (name != null)  spec = spec.and(UserSpecification.likeName(name));
return userDetailsRepository.findAll(spec, PageRequest.of(0, 20, Sort.by("name")));
```

## 5. The query styles together

| Style | Use when |
|---|---|
| `findById`, `save`, `findAll` | built in basics |
| Derived query | one or two simple conditions |
| JPQL `@Query` | fixed query with joins or DTOs |
| Native query | DB specific SQL, bulk or reporting queries |
| Criteria API | dynamic conditions, but you accept the boilerplate |
| **Specification API** | dynamic, reusable, composable conditions with almost no boilerplate |

**In simple words:** a specification is a small reusable "filter card" (phone equals, name contains). You pick the cards you need, combine them with and/or/not, hand them to the repository, and JPA builds and runs the whole query.

---

<!-- nav -->
⬅ [30 Spring Boot – JPA, Part 9: Native Queries and the Criteria API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/30_JPA_Part9_Native_and_Criteria_API_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [32 Spring Boot – Common Web Attacks: CSRF, XSS, CORS, SQL Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/32_Attacks_Notes.md) ➡
<!-- nav -->
