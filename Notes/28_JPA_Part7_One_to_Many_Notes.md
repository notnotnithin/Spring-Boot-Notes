# Spring Boot – JPA, Part 7: One-to-Many, Many-to-One and Many-to-Many (Spring Boot #28)

<!-- nav -->
⬅ [27 Spring Boot – JPA, Part 6: Association Types, One-to-One, Cascade and Fetch](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/27_JPA_Part6_One_to_One_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [29 Spring Boot – JPA, Part 8: Derived Queries, JPQL, N+1 Problem](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/29_JPA_Part8_Derived_and_JPQL_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1CkoG2O9NsYu33qYaspn5k4bFlP2rt8LM/view?usp=drive_link (typed notes), handwritten notes https://drive.google.com/file/d/1iZW9GWDyQH_64vq3syuWkkx7xtBkFkmZ/view?usp=drive_link (covering JPA Parts 6 to 10). The generated tables and the orphan behaviour were verified by running on Spring Boot 3.5 with H2.

Prerequisite: [27 JPA Part 6](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/27_JPA_Part6_One_to_One_Notes.md) (cascade types, eager and lazy, owner and inverse side).

## 1. `@OneToMany` unidirectional

**One entity is associated with multiple records of another entity:** a user can have many orders. The reference exists **in 1 direction only:** from parent to child.

Since it is 1:Many, **a NEW TABLE is created to store the mapping:** 1 parent has multiple children, and we cannot store multiple child ids in 1 parent row. **By default it is lazy loading:** when we query parents, the child rows are not fetched.

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    private String name;
    private String phone;

    @OneToMany(cascade = CascadeType.ALL)
    private List<OrderDetails> orderDetails = new ArrayList<>();

    // constructors, getters and setters
}

@Table(name = "order_details")
@Entity
public class OrderDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String productName;

    // getters and setters
}
```

![Table layouts](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/28_JPA_Part7_One_to_Many_Notes-01.png)

(Verified: Hibernate creates a join table named `<owner table>_<field name>`, here `user_details_order_details`, with two columns holding the parent id and the child id.)

### Avoid the extra table: `@JoinColumn`

`@JoinColumn` tells JPA that we want to store the **FK in the child table** instead of creating a new table:

```java
@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;
    private String name;
    private String phone;

    @OneToMany(cascade = CascadeType.ALL)
    @JoinColumn(name = "user_id_fk", referencedColumnName = "userId")
    private List<OrderDetails> orderDetails = new ArrayList<>();
}
```

`order_details` now has a column `user_id_fk` (verified: `id, user_id_fk, product_name`).

**1. INSERT** (one POST with a user and its orders inserts the user, the orders, and fills the FK, thanks to `cascade = ALL`).

**2. GET (lazy):**

```java
@GetMapping("/user/{id}")
public UserDetailsDTO fetchUser(@PathVariable Long id) {
    UserDetails output = userDetailsService.findByID(id);
    System.out.println("going to map UserDetails to UserDTO");
    UserDetailsDTO userDTO = output.mapUserDetailsToUserDTO();
    return userDTO;
}

public class UserDetailsDTO {

    private Long id;
    private String name;
    private String phone;
    private List<OrderDetails> orders;

    // constructor to populate from the UserDetails entity
    public UserDetailsDTO(UserDetails userDetails) {
        this.id = userDetails.getUserId();
        this.name = userDetails.getName();
        this.phone = userDetails.getPhone();
        System.out.println("going to query order table here now");
        this.orders = userDetails.getOrderDetails();
    }
}
```

The console shows: first the `SELECT` from `user_details` only, then `going to map UserDetails to UserDTO`, and the `SELECT` from `order_details` appears only at `going to query order table here now`, when the lazy list is touched.

**EAGER fetch:**

```java
@OneToMany(cascade = CascadeType.ALL, fetch = FetchType.EAGER)
@JoinColumn(name = "user_id_fk", referencedColumnName = "userId")
private List<OrderDetails> orderDetails = new ArrayList<>();
```

Returning the entity itself now works: the orders are loaded together with the user (one query with a join, or two selects). **Prefer lazy plus an explicit fetch (`JOIN FETCH`, entity graph) when you need the children,** since eager fetching on a collection pulls the children every time.

### Cascade types and their impact

| Cascade type | Impact |
|---|---|
| `PERSIST` | saving the user (parent) also saves the related orders (children) |
| `MERGE` | updating the user also updates the orders |
| `REMOVE` | deleting the user also deletes the orders |
| `ALL` | includes all cascade operations |

### Orphan removal

**Orphan removal automatically removes a child entry when the child is removed from the parent's collection.**

```java
@GetMapping("/user/{id}")
public UserDetails testOrphan(@PathVariable Long id) {
    UserDetails output = userDetailsService.findByID(id);
    output.getOrderDetails().remove(0);             // remove the first order from the collection
    userDetailsService.saveUser(output);
    return output;
}
```

```java
@OneToMany(cascade = CascadeType.ALL, orphanRemoval = false)
@JoinColumn(name = "user_id_fk", referencedColumnName = "userId")
private List<OrderDetails> orderDetails = new ArrayList<>();
```

1st: INSERT a user with orders. 2nd: the orphan test **with `orphanRemoval = false`:** the order is removed from the **list in memory** (the persistence context knows all the information present in memory, so the response shows one order fewer), but in the DB **the child row is still there,** only its **FK is set to `null`** (verified: 2 rows remain, one with `user_id_fk = null`).

With **`orphanRemoval = true`:**

```java
@OneToMany(cascade = CascadeType.ALL, orphanRemoval = true)
@JoinColumn(name = "user_id_fk", referencedColumnName = "userId")
private List<OrderDetails> orderDetails = new ArrayList<>();
```

the removed order's **row is deleted** from `order_details`.

## 2. `@OneToMany` bidirectional

The **parent references the children, and each child references the parent.** It has two sides:

### 2.1 Inverse side (the `@OneToMany` parent)

**No foreign key is created in its table;** it only holds the object reference. It uses `mappedBy`:

```java
@Table(name = "user_details")
@Entity
@JsonIdentityInfo(
    generator = ObjectIdGenerators.PropertyGenerator.class,
    property = "userId")
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;

    private String name;
    private String phone;

    @OneToMany(mappedBy = "userDetails", cascade = CascadeType.ALL)
    private List<OrderDetails> orderDetails = new ArrayList<>();

    // getters and setters; the setter keeps both sides in sync:
    public void setOrderDetails(List<OrderDetails> orderDetails) {
        this.orderDetails = orderDetails;
        for (OrderDetails order : orderDetails) {
            order.setUserDetails(this);        // set the owning side, otherwise the FK stays null
        }
    }
}
```

### 2.2 Owning side (the `@ManyToOne` child)

**Holds the foreign key** relationship in its table:

```java
@Table(name = "order_details")
@Entity
@JsonIdentityInfo(
    generator = ObjectIdGenerators.PropertyGenerator.class,
    property = "id")
public class OrderDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String productName;

    @ManyToOne
    @JoinColumn(name = "user_id_owing_fk", referencedColumnName = "userId")
    private UserDetails userDetails;

    // getters and setters
}
```

`order_details` has the column `user_id_owing_fk` (verified). **The owning side is always the MANY side** (the table that stores the FK). The `@JsonIdentityInfo` on both entities avoids the infinite JSON recursion (see [27 Part 6](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/27_JPA_Part6_One_to_One_Notes.md)); a DTO is the cleaner option.

Important: **keep both sides in sync in code** (`order.setUserDetails(user)` and `user.getOrderDetails().add(order)`), because only the owning side writes the FK column.

## 3. `@ManyToOne` unidirectional

Generally we talk from the **child's perspective:** *many orders can be placed by 1 user.* The user is still the parent and the orders are the children, but **the parent does not have a reference to the children; each child has a reference to the parent.**

```java
@RestController
@RequestMapping(value = "/api/")
public class OrderController {

    @Autowired
    OrderService orderService;

    @GetMapping("/order/{id}")
    public OrderDetails fetchUser(@PathVariable Long id) {
        return orderService.findByID(id);
    }

    @PostMapping(path = "/order")
    public OrderDetails insertOrder(@RequestBody OrderDetails orderDetails) {
        return orderService.saveOrder(orderDetails);
    }
}

@Table(name = "user_details")
@Entity
public class UserDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long userId;

    private String name;
    private String phone;

    // getters and setters  (no reference to orders)
}

@Table(name = "order_details")
@Entity
public class OrderDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String productName;

    @ManyToOne(cascade = CascadeType.ALL)
    @JoinColumn(name = "user_id_owing_fk", referencedColumnName = "userID")
    private UserDetails userDetails;

    // getter and setter
}
```

Posting an order with its user inserts the user (cascade) and the order with the FK. **`@ManyToOne` bidirectional is the same as the `@OneToMany` bidirectional** shown above (just seen from the other side).

`@ManyToOne(cascade = ALL)` is risky in real code: removing one order would try to remove the shared user. Cascade usually flows from the **one** side to the **many** side, not the other way round.

## 4. `@ManyToMany`

### 4.1 Unidirectional: reference from one way only

An order can have many products and a product can be in many orders. A **join table** holds the pairs:

```java
@Table(name = "order_details")
@Entity
public class OrderDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long orderNo;

    @ManyToMany(cascade = CascadeType.ALL)
    @JoinTable(
        name = "order_product",                                           // new join table name
        joinColumns = @JoinColumn(name = "order_id"),                     // foreign key for Order
        inverseJoinColumns = @JoinColumn(name = "product_id")             // foreign key for Product
    )
    private List<ProductDetails> productDetails = new ArrayList<>();

    // getters and setters
}

@Table(name = "product_details")
@Entity
public class ProductDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long productId;

    private String name;
    private double price;

    // getters and setters
}
```

![Join table](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/28_JPA_Part7_One_to_Many_Notes-02.png)

(Verified: `order_product (order_id, product_id)`.)

Flow used in the video:

**1st: create the products** (`POST /api/product`):

```java
@RestController
@RequestMapping(value = "/api/")
public class ProductController {

    @Autowired
    ProductService productService;

    @PostMapping(path = "/product")
    public ProductDetails insertUser(@RequestBody ProductDetails product) {
        return productService.saveProduct(product);
    }
}
```

**2nd: create multiple orders** that point to the existing products. Because `cascade = ALL` includes `PERSIST`, passing a detached product object would make JPA try to insert it again; so load the **managed** products first:

```java
@PostMapping(path = "/order")
public OrderDetails insertOrder(@RequestBody OrderDetails orderDetail) {

    List<ProductDetails> managedProducts = orderDetail.getProductDetails().stream()
            .map(product -> productService.findByID(product.getProductId()))
            .collect(Collectors.toList());

    orderDetail.setProductDetails(managedProducts);
    return orderService.saveOrder(orderDetail);
}
```

(For many-to-many, `CascadeType.PERSIST` / `MERGE` are fine but **avoid `REMOVE` / `ALL`:** deleting one order must not delete products shared by other orders.)

### 4.2 Bidirectional

Since it is many to many, **anyone can be the owning and the inverse side.** Here `OrderDetails` owns the join table and `ProductDetails` is the inverse side with `mappedBy`:

```java
@Table(name = "order_details")
@Entity
public class OrderDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long orderNo;

    @ManyToMany(cascade = CascadeType.ALL)
    @JoinTable(
        name = "order_product",
        joinColumns = @JoinColumn(name = "order_id"),
        inverseJoinColumns = @JoinColumn(name = "product_id")
    )
    private List<ProductDetails> productDetails = new ArrayList<>();
    // getters and setters
}

@Table(name = "product_details")
@Entity
public class ProductDetails {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long productId;

    private String name;
    private double price;

    @ManyToMany(mappedBy = "productDetails")
    @JsonIgnore
    List<OrderDetails> orders = new ArrayList<>();
    // getters and setters
}
```

`@JsonIgnore` on the inverse side stops the JSON recursion.

Use a `Set` instead of a `List` for many-to-many collections in real projects: removing from a `List` can make Hibernate delete and re-insert the whole join table content for that owner.

## 5. Summary of the relationships

| Relationship | Owner side (holds FK / join table) | Default fetch | Notes |
|---|---|---|---|
| `@OneToOne` | the side with `@JoinColumn` | EAGER | FK column `<field>_id` by default |
| `@OneToMany` alone | a **join table** is created | LAZY | use `@JoinColumn` for an FK in the child table instead |
| `@OneToMany` + `@ManyToOne` (bidirectional) | the **`@ManyToOne` (many) side** | LAZY / EAGER | parent has `mappedBy`, no FK |
| `@ManyToOne` alone | the many side | EAGER | cascade to the "one" side is dangerous |
| `@ManyToMany` | a **join table** (`@JoinTable`) | LAZY | one side `mappedBy`; avoid cascade REMOVE |

**In simple words:** one-to-many is "a user has many orders". The foreign key is always stored on the "many" side (the order points to its user), and a separate join table is only needed when you do not want to or cannot store it there (many-to-many). When both sides know each other, the "many" side owns the link, and you must keep both sides updated in your code.

---

<!-- nav -->
⬅ [27 Spring Boot – JPA, Part 6: Association Types, One-to-One, Cascade and Fetch](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/27_JPA_Part6_One_to_One_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [29 Spring Boot – JPA, Part 8: Derived Queries, JPQL, N+1 Problem](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/29_JPA_Part8_Derived_and_JPQL_Notes.md) ➡
<!-- nav -->
