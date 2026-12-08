# Spring Boot – JPA, Part 6: Association Types, One-to-One, Cascade and Fetch (Spring Boot #27)

<!-- nav -->
⬅ [26 Spring Boot – JPA, Part 5: Mapping Classes to Tables (DTO to Table)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/26_JPA_Part5_DTO_to_Table_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [28 Spring Boot – JPA, Part 7: One-to-Many, Many-to-One and Many-to-Many](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/28_JPA_Part7_One_to_Many_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1Vss45B7tJUKZCOGjirGR_gld56QYO6eL/view?usp=drive_link (typed notes), handwritten notes https://drive.google.com/file/d/1iZW9GWDyQH_64vq3syuWkkx7xtBkFkmZ/view?usp=drive_link (covering JPA Parts 6 to 10). The generated table structures, cascade behaviour and the lazy loading JSON failure below were run on Spring Boot 3.5 with H2.

Prerequisite: [26 JPA Part 5](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/26_JPA_Part5_DTO_to_Table_Notes.md). An **association** tells JPA how two entities (two tables) are related:

- **One-to-One:** `@OneToOne`, unidirectional and bidirectional (this part)
- **One-to-Many:** `@OneToMany` with `mappedBy` and `cascade` ([28 Part 7](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/28_JPA_Part7_One_to_Many_Notes.md))
- **Many-to-One:** `@ManyToOne`
- **Many-to-Many:** `@ManyToMany` with join tables
- Unidirectional vs bidirectional mappings, **cascading operations** (`CascadeType` options), **orphan removal** and **fetch types** (eager vs lazy loading)

## 1. `@OneToOne` unidirectional

One entity (A) references **only one instance** of another entity (B), and the reference exists **in one direction only:** from the parent (A) to the child (B).

![One to one](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/27_JPA_Part6_One_to_One_Notes-01.png)

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String phone;

    @OneToOne(cascade = CascadeType.ALL)
    private UserAddress userAddress;

    // constructors, getters and setters
}

@Entity
@Table(name = "user_address")
public class UserAddress {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String street;
    private String city;
    private String state;
    private String country;
    private String pinCode;

    // constructors, getters and setters
}
```

By default **Hibernate chooses:**

- the **foreign key (FK) column name** as `<field_name>_id`, so for `userAddress` it created the FK column **`user_address_id`** in `user_details`,
- and it points to the **primary key (PK)** of the other table.

(Verified: the `user_details` table has columns `id, user_address_id, name`.)

### `@JoinColumn` for more control

```java
@OneToOne(cascade = CascadeType.ALL)
@JoinColumn(name = "address_id", referencedColumnName = "id")
private UserAddress userAddress;
```

`name` is the FK column in this table; `referencedColumnName` is the column it points to in the other table.

### Composite key reference: `@JoinColumns`

When the other entity has a **composite key,** use `@JoinColumns` and map all the columns:

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String phone;

    @OneToOne(cascade = CascadeType.ALL)
    @JoinColumns({
        @JoinColumn(name = "address_street", referencedColumnName = "street"),
        @JoinColumn(name = "address_pin_code", referencedColumnName = "pinCode")
    })
    private UserAddress userAddress;
}

@Entity
@Table(name = "user_address")
public class UserAddress {

    @EmbeddedId
    private UserAddressCK id;

    private String city;
    private String state;
    private String country;
}

@Embeddable
public class UserAddressCK {
    private String street;
    private String pinCode;
    // getters and setters
}
```

## 2. Cascade types

**Without a `CascadeType`, any operation on the parent does not affect the child entity.** Managing child entities explicitly can be error prone.

![Cascade types](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/27_JPA_Part6_One_to_One_Notes-02.png)

### `CascadeType.PERSIST`

**Persisting (inserting) the `UserDetails` automatically persists its `UserAddress`.**

```java
@OneToOne(cascade = CascadeType.PERSIST)
@JoinColumn(name = "address_id", referencedColumnName = "id")
private UserAddress userAddress;
```

```java
@PostMapping(path = "/user")
public UserDetails insertUser(@RequestBody UserDetails userDetails) {
    return userDetailsService.saveUser(userDetails);      // inserts user_address first, then user_details
}
```

(Verified: one `save` of a user with a new address inserted both rows.)

### `CascadeType.MERGE`

**Updating the `UserDetails` automatically updates its `UserAddress`.** First see what happens with **only `PERSIST`:**

```java
@PutMapping(path = "/user/{id}")
public UserDetails updateUser(@PathVariable Long id, @RequestBody UserDetails userDetails) {
    return userDetailsService.updateUser(id, userDetails);
}

public UserDetails updateUser(Long id, UserDetails user) {
    Optional<UserDetails> existingUser = userDetailsRepository.findById(id);
    if (existingUser.isPresent()) {
        // we use the same "save" method to update: internally it checks whether the entity is new
        // by looking at the ID field. Since we pass the ID in the request body, it updates instead of inserting.
        return userDetailsRepository.save(user);
    }
    return null;
}
```

**Result of the update (changes made in both `UserDetails` and `UserAddress`): only the `UserDetails` changes are reflected.** The address change is ignored because `merge` is not cascaded.

To cascade **both insert and update** we need **`PERSIST` + `MERGE`:**

```java
@OneToOne(cascade = { CascadeType.PERSIST, CascadeType.MERGE })
@JoinColumn(name = "address_id", referencedColumnName = "id")
private UserAddress userAddress;
```

### `CascadeType.REMOVE`

**Deleting the `UserDetails` automatically deletes its `UserAddress`.**

```java
@DeleteMapping("/{id}")
public ResponseEntity<Void> deleteUser(@PathVariable Long id) {
    userDetailsService.deleteUser(id);
    return ResponseEntity.noContent().build();
}

public void deleteUser(Long userId) {
    userDetailsRepository.deleteById(userId);
}

@OneToOne(cascade = { CascadeType.PERSIST, CascadeType.MERGE, CascadeType.REMOVE })
@JoinColumn(name = "address_id", referencedColumnName = "id")
private UserAddress userAddress;
```

(Verified: after the user was removed, the address row was gone too.)

### `CascadeType.REFRESH` and `CascadeType.DETACH`

Both are **less frequently used.**

**REFRESH:** `userDetailsRepository.save(user)` internally goes through the `EntityManager`, whose **first level cache** (persistence context) serves entities from memory. Sometimes we want to **bypass the first level cache.** `EntityManager` has a method **`refresh`** which **reads the entity's values directly from the DB** instead of the first level cache.

With `CascadeType.REFRESH` we tell JPA to read **not only the parent but also its child entities** from the DB: whenever `refresh()` is called on `UserDetails`, the `UserAddress` is refreshed from the DB too.

```java
@OneToOne(cascade = { CascadeType.REFRESH })
@JoinColumn(name = "address_id", referencedColumnName = "id")
private UserAddress userAddress;
```

**DETACH:** like `persist`, `remove` and `refresh`, `EntityManager` also has **`detach`**, which removes the given entity from the **persistence context** (JPA no longer manages its life cycle). With `CascadeType.DETACH` the child is detached together with the parent:

```java
@OneToOne(cascade = { CascadeType.DETACH })
@JoinColumn(name = "address_id", referencedColumnName = "id")
private UserAddress userAddress;
```

### `CascadeType.ALL`

All the capabilities: **PERSIST, MERGE, REMOVE, REFRESH and DETACH.**

| CascadeType | Effect on the child when the parent is... |
|---|---|
| `PERSIST` | saved (inserted) |
| `MERGE` | updated (merged) |
| `REMOVE` | deleted |
| `REFRESH` | refreshed from the DB |
| `DETACH` | detached from the persistence context |
| `ALL` | all of the above |

## 3. Eager and lazy loading (the GET operation)

We saw insert, update and remove. **What about GET? Are child entities always loaded along with the parent?** It has two parts:

### 3.1 Eager loading

The associated entity is **loaded immediately along with the parent entity.** **Default for `@OneToOne` and `@ManyToOne`.** JPA assumes that since there is only **1 child** it is possibly needed whenever the parent is accessed.

### 3.2 Lazy loading

The associated entity is **NOT loaded immediately.** It is loaded only when **explicitly accessed,** like when we call `userDetail.getUserAddress()`. **Default for `@OneToMany` and `@ManyToMany`:** since many child rows may exist, returning all of them could hurt performance.

We can control the default:

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String phone;

    @OneToOne(cascade = CascadeType.ALL, fetch = FetchType.LAZY)
    @JoinColumn(name = "address_id", referencedColumnName = "id")
    private UserAddress userAddress;
}
```

```java
@GetMapping("/user/{id}")
public UserDetails fetchUser(@PathVariable Long id) {
    return userDetailsService.findByID(id);
}
```

### The lazy loading problem: the GET fails

**The GET operation fails** while building the response. Because `UserAddress` is loaded lazily, at the time of JSON creation its data is missing (a **proxy** stands in its place), and a library like **Jackson** does not know how to serialize it, so it fails while constructing the response (verified: `InvalidDefinitionException`, no serializer for the Hibernate proxy).

*Why does the INSERT not show this issue?* Because during an insert we put the data in the DB **and** in the persistence context (first level cache), so the `UserAddress` is already in memory. The response of the same insert request is built from the persistence context with **no DB call.**

Two ways to solve it:

**1. `@JsonIgnore`:** removes the `UserAddress` field totally from the JSON, for **both** lazy and eager loading.

```java
@OneToOne(cascade = CascadeType.ALL, fetch = FetchType.LAZY)
@JoinColumn(name = "address_id", referencedColumnName = "id")
@JsonIgnore
private UserAddress userAddress;
```

**2. Use a DTO (Data Transfer Object):** **cleaner and recommended.** Instead of sending the entity directly, first map it to a DTO.

```java
@GetMapping("/user/{id}")
public UserDetailsDTO fetchUser(@PathVariable Long id) {
    return userDetailsService.findByID(id).toDTO();
}

public class UserDetailsDTO {

    private Long id;
    private String name;
    private String phone;
    private String address;

    // constructor to populate from the UserDetails entity
    public UserDetailsDTO(UserDetails userDetails) {
        this.id = userDetails.getId();
        this.name = userDetails.getName();
        this.phone = userDetails.getPhone();
        System.out.println("going to query user address here now");
        this.address = userDetails.getUserAddress() != null
                ? userDetails.getUserAddress().getStreet() : null;
    }
}

@Entity
public class UserDetails {
    // ...
    public UserDetailsDTO toDTO() {
        return new UserDetailsDTO(this);
    }
}
```

The log line `going to query user address here now` shows that the address `SELECT` happens **when the DTO constructor touches the lazy field.** (This works because `open-in-view` keeps the session open until the response is built; with `spring.jpa.open-in-view=false`, touching a lazy field outside a transaction throws `LazyInitializationException`. Map to the DTO **inside** the `@Transactional` service method to be safe.)

## 4. `@OneToOne` bidirectional

Both entities hold a reference to each other: `UserDetails` has a reference to `UserAddress`, and `UserAddress` also has a reference back to `UserDetails` (**only in the object, not in the DB table**).

- **Owner side:** holds the **foreign key** in its table (`@JoinColumn`).
- **Inverse side:** **no foreign key** is created in its table; it only holds the **object reference** to the owning entity, declared with **`mappedBy`.**

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private String phone;

    @OneToOne(cascade = CascadeType.ALL)                         // owner side
    @JoinColumn(name = "address_id", referencedColumnName = "id")
    private UserAddress userAddress;
}

@Entity
@Table(name = "user_address")
public class UserAddress {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String street;
    private String city;
    private String state;
    private String country;
    private String pinCode;

    @OneToOne(mappedBy = "userAddress", fetch = FetchType.EAGER)   // inverse side
    private UserDetails userDetails;
}
```

The **table looks exactly the same as the unidirectional one,** but now we can **go backward** from `UserAddress` to `UserDetails`:

```java
@RestController
@RequestMapping(value = "/api/")
public class UserAddressController {

    @Autowired
    UserAddressService userAddressService;

    @GetMapping("/user-address/{id}")
    public UserAddress fetchUser(@PathVariable Long id) {
        return userAddressService.findByID(id);
    }
}
```

Observe the behaviour: 1st, insert as before using the `UserDetails` controller API. 2nd, the **GET of `UserAddress` fails with infinite recursion.**

### Infinite recursion in bidirectional mappings

During response construction:

1. Jackson starts serializing `UserAddress`.
2. It meets `UserDetails` inside it and starts serializing it.
3. Inside `UserDetails` it meets `UserAddress` again, and the loop never ends (`StackOverflowError`).

Solutions:

**1. `@JsonManagedReference` and `@JsonBackReference`**

- `@JsonManagedReference`: use only on the **owning** entity's field. It tells Jackson to **go ahead and serialize the child entity.**
- `@JsonBackReference`: use only on the **inverse / child** entity's field. It tells Jackson **not to serialize the parent entity.**

```java
@Entity
@Table(name = "user_details")
public class UserDetails {
    // ...
    @OneToOne(cascade = CascadeType.ALL)
    @JoinColumn(name = "address_id", referencedColumnName = "id")
    @JsonManagedReference
    private UserAddress userAddress;
}

@Entity
@Table(name = "user_address")
public class UserAddress {
    // ...
    @OneToOne(mappedBy = "userAddress", fetch = FetchType.EAGER)
    @JsonBackReference
    private UserDetails userDetails;
}
```

The back side is then omitted from the JSON.

**2. `@JsonIdentityInfo`:** *Is there a way to load the associated entity from both sides but still avoid the infinite recursion?* Yes. During serialization, Jackson gives a **unique id** to each entity (based on a property field). With it Jackson knows **whether that entity was already serialized before,** and then it **skips** the serialization (writes just its id).

```java
@Table(name = "user_details")
@Entity
@JsonIdentityInfo(
    generator = ObjectIdGenerators.PropertyGenerator.class,
    property = "id"                 // any unique field of the entity, generally the PK
)
public class UserDetails { ... }

@Entity
@Table(name = "user_address")
@JsonIdentityInfo(
    generator = ObjectIdGenerators.PropertyGenerator.class,
    property = "id"
)
public class UserAddress { ... }
```

**3. Best practice:** return **DTOs** from controllers and never serialize entities with back references at all.

## 5. Summary

| Topic | Remember |
|---|---|
| FK name default | `<field>_id`, points to the other table's PK |
| `@JoinColumn` | choose the FK column name and the referenced column |
| Owner side | has `@JoinColumn`, the FK lives in its table |
| Inverse side | `mappedBy`, no FK |
| Cascade | nothing cascades unless you ask: `PERSIST` (insert), `MERGE` (update), `REMOVE` (delete), `REFRESH`, `DETACH`, `ALL` |
| Fetch default | `@OneToOne` / `@ManyToOne` = EAGER, `@OneToMany` / `@ManyToMany` = LAZY |
| Lazy + JSON | fails on the proxy: use a **DTO** (or `@JsonIgnore`) |
| Bidirectional + JSON | infinite recursion: DTO, or `@JsonManagedReference` / `@JsonBackReference`, or `@JsonIdentityInfo` |

**In simple words:** an association is a link between two tables. Cascade says "when I do this to the parent, do it to the child too". Fetch says "bring the child with the parent now, or only when I ask". And never hand raw entities with links back and forth to the JSON writer, hand it a plain DTO.

---

<!-- nav -->
⬅ [26 Spring Boot – JPA, Part 5: Mapping Classes to Tables (DTO to Table)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/26_JPA_Part5_DTO_to_Table_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [28 Spring Boot – JPA, Part 7: One-to-Many, Many-to-One and Many-to-Many](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/28_JPA_Part7_One_to_Many_Notes.md) ➡
<!-- nav -->
