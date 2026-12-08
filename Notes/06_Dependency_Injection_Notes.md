# Spring Boot – Dependency Injection (Spring Boot #6)

<!-- nav -->
⬅ [05 Spring Boot – Bean and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/05_Bean_and_its_Lifecycle_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [07 Spring Boot – Bean Scope](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/07_Bean_Scope_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1X04R94t_JHLABFC58MKL7rgh5XuFSSrK/view?usp=drive_link (typed notes), handwritten versions https://drive.google.com/file/d/1e-kG19FdiHG4t2r2eBwWq6Rp0_vEbYwF/view?usp=drive_link and https://drive.google.com/file/d/1nW3nVdxYPct3mY7jBxTl11QLKcHrJPqr/view?usp=drive_link.

## 1. What is Dependency Injection

- Using DI we can make our class **independent of its dependencies.**
- It helps to **remove the dependency on a concrete implementation** and **inject the dependencies from an external source.**

![DI idea](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/06_Dependency_Injection_Notes-01.png)

### The problem first

```java
public class Order {
    public Order() { System.out.println("initializing Order"); }
}

public class User {
    Order order = new Order();

    public User() { System.out.println("initializing user"); }
}
```

Issues with this class structure:

1. **`User` and `Order` are tightly coupled.** Suppose the `Order` creation logic changes, say in future `Order` becomes an **interface** with many concrete classes. Then `User` has to be changed: `Order order = new OnlineOrder();`

```java
public interface Order { }
public class OnlineOrder implements Order { }
public class OfflineOrder implements Order { }

public class User {
    Order order = new OnlineOrder();     // User must change every time
}
```

2. It **breaks the Dependency Inversion Principle (DIP)** of the SOLID principles. This principle says: **do not depend on a concrete implementation, depend on an abstraction.**

Following DIP: `User` only holds an `Order` and receives it from outside:

```java
public class User {
    Order order;

    public User(Order orderObj) {
        this.order = orderObj;
    }
}
```

In Spring Boot, we achieve this **through Dependency Injection:**

```java
@Component
public class User {
    @Autowired
    Order order;
}

@Component
public class Order { }
```

**`@Autowired` first looks for a bean of the required type.** If one bean is found, Spring injects it.

## 2. Different ways of injection, and which one is better

1. Field injection
2. Setter injection
3. Constructor injection

### 2.1 Field injection

The dependency is set **directly into the fields** of the class. Spring uses **reflection**: it iterates over the fields and resolves the dependency.

```java
@Component
public class User {

    @Autowired
    Order order;

    public User() { System.out.println("User initialized"); }
}

@Lazy
@Component
public class Order {
    public Order() { System.out.println("order initialized"); }
}
```

**Advantage:** very simple and easy to use.

**Disadvantages:**

1. **Cannot be used with immutable fields:** `@Autowired public final Order order;` is not possible.
2. **Chances of `NullPointerException`:** if the object is created manually (not by Spring) the field is never set:

```java
User userObj = new User();
userObj.process();     // NullPointerException at User.process, because order is null
```

Also, with field injection the dependency is `null` while the **constructor** runs (verified: the constructor prints `dep=null`, the field is filled right after).

3. **Unit testing is difficult:** setting a mock dependency into the field needs reflection. `@InjectMocks` does it internally through reflection:

```java
class UserTest {

    @Mock
    private Order orderMockObj;

    @InjectMocks
    private User user;

    @BeforeEach
    public void setup() {
        MockitoAnnotations.openMocks(this);
    }
}
```

(without Mockito's help you would have to do `orderMockObj = Mockito.mock(Order.class); this.user = new User();` and then still have no way to set the private field.)

### 2.2 Setter injection

The dependency is set using a **setter method annotated with `@Autowired`.**

```java
@Component
public class User {

    Order order;

    public User() { System.out.println("User initialized"); }

    @Autowired
    public void setOrderDependency(Order order) {
        this.order = order;
    }
}
```

**Advantages:**

- The dependency **can be changed any time after the object creation** (because the field cannot be marked `final`).
- **Ease of testing:** we can pass a mock object easily through the setter.

**Disadvantages:**

- The field **cannot be marked `final`**, so we cannot make the class immutable.
- Difficult to read and maintain: as a standard, an object should be fully initialised **during object creation**; setters allow a half-built object.

### 2.3 Constructor injection (recommended)

The dependency gets resolved **at the time of initialisation of the object itself.**

```java
@Component
public class User {

    private final Order order;

    @Autowired
    public User(Order order) {
        this.order = order;
        System.out.println("User initialized");
    }
}
```

- When **only 1 constructor** is present, `@Autowired` on the constructor is **not mandatory** (from Spring 4.3).
- When **more than 1 constructor** is present, `@Autowired` on the constructor is **mandatory.** Otherwise Spring uses the no-arg constructor (verified: it picks `Multi()` and the dependency stays unset), and if there is no default constructor you get `BeanInstantiationException: No default constructor found`.

```java
@Component
public class Invoice {
    public Invoice() { System.out.println("invoice initialized"); }
}

@Component
public class Order {
    Invoice invoice;

    public Order() { System.out.println("order initialized"); }

    @Autowired          // mandatory because there are two constructors
    public Order(Invoice invoice) { this.invoice = invoice; }
}
```

### Why constructor injection is recommended

1. **All mandatory dependencies are created at the time of initialisation itself.** 100% sure that our object is fully initialised with its mandatory dependencies:
   - avoids `NullPointerException` at runtime
   - unnecessary null checks can be avoided
2. We can create **immutable objects** (`private final Order order;`).
3. **Fail fast:** a missing dependency fails **at startup** rather than at run time (with field injection, a manually created object has `order == null` and fails only when used; with a constructor you cannot create it without passing the dependency, the compiler tells you).
4. **Easy unit testing,** no reflection or Mockito magic needed:

```java
class UserTest {
    private Order orderMockObj;
    private User user;

    @BeforeEach
    public void setup() {
        this.orderMockObj = Mockito.mock(Order.class);
        this.user = new User(orderMockObj);
    }
}
```

| | Field | Setter | Constructor |
|---|---|---|---|
| Simple to write | yes | medium | slightly more code |
| `final` / immutable | no | no | **yes** |
| Easy to test | no (reflection) | yes | **yes** |
| Half-built object possible | yes | yes | **no** |
| Recommended | no | optional dependencies | **yes, mandatory dependencies** |

## 3. Common issues with Dependency Injection

### 3.1 Circular dependency

```java
@Component
public class Order {
    @Autowired
    Invoice invoice;

    public Order() { System.out.println("order initialized"); }
}

@Component
public class Invoice {
    @Autowired
    Order order;

    public Invoice() { System.out.println("invoice initialized"); }
}
```

Startup fails:

```
Description:
The dependencies of some of the beans in the application context form a cycle:
   invoice ... order
```

(Spring Boot prohibits circular references by default. Verified: field-injected cycle fails with `BeanCurrentlyInCreationException`; setting `spring.main.allow-circular-references=true` makes it start, but that is a last resort, not a fix. Constructor injection cycles always fail because neither object can be built first.)

![Solutions](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/06_Dependency_Injection_Notes-02.png)

**Solutions:**

**1. Refactor the code and remove the cycle.** First and foremost. For example, the common code both depend on can be taken out into a separate class. That breaks the cycle.

**2. `@Lazy` on the `@Autowired` injection.** Spring creates a **proxy bean** instead of creating the real bean instance immediately during application startup, so neither side waits for the other at startup.

```java
@Component
@Lazy
public class Order {
    public Order() { System.out.println("order initialized"); }
}

@Component
public class Invoice {

    @Lazy
    @Autowired
    public Order order;

    public Invoice() { System.out.println("invoice initialized"); }
}
```

Without `@Lazy` the startup fails; with `@Lazy` on the field the log shows the application started normally. (Verified for constructor injection too: `A3(@Lazy B3 b)` started fine and printed both beans built.)

**3. Using `@PostConstruct`.** Wire one side after both beans exist, with a setter:

```java
@Component
public class Order {

    @Autowired
    Invoice invoice;

    public Order() { System.out.println("Order initialized"); }

    @PostConstruct
    public void initialize() {
        invoice.setOrder(this);
    }
}

@Component
public class Invoice {

    Order order;

    public Invoice() { System.out.println("Invoice initialized"); }

    public void setOrder(Order order) {
        this.order = order;
    }
}
```

`Invoice` no longer asks Spring for `Order`; `Order` hands itself over once it is fully built.

### 3.2 Unsatisfied dependency: two beans of the same type

```java
public interface Order { }

@Component
public class OnlineOrder implements Order {
    public OnlineOrder() { System.out.println("online order initialized"); }
}

@Component
public class OfflineOrder implements Order {
    public OfflineOrder() { System.out.println("Offline order initialized"); }
}

@Component
public class User {
    @Autowired
    Order order;          // which one?

    public User() { System.out.println("User initialized"); }
}
```

```
APPLICATION FAILED TO START
UnsatisfiedDependencyException: Error creating bean with name 'user'
```

(The root cause is `NoUniqueBeanDefinitionException: expected single matching bean but found 2: onlineOrder, offlineOrder`. Verified.)

**Solution 1: `@Primary`.** Mark one implementation as the default. If Spring does not know which bean to use, it **automatically picks the one marked with `@Primary`.**

```java
@Primary
@Component
public class OnlineOrder implements Order { }

@Component
public class OfflineOrder implements Order { }
```

(Verified: `User` received the `@Primary` bean.)

**Solution 2: `@Qualifier`.** Name the bean you want at the injection point:

```java
@Component("onlineOrderName")
public class OnlineOrder implements Order { }

@Component("offlineOrderName")
public class OfflineOrder implements Order { }

@Component
public class User {

    @Qualifier("offlineOrderName")
    @Autowired
    Order order;
}
```

Output: `Offline order initialized`, then `User initialized`.

> Other things that decide: if neither `@Primary` nor `@Qualifier` is used, Spring falls back to matching the **field / parameter name** with the bean name (an `Order onlineOrder` field matches the bean named `onlineOrder`). If one injection point must receive all of them, ask for `List<Order>` or `Map<String, Order>`. For choosing one implementation by configuration, see [08 Dynamic initialized Beans](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/08_Dynamic_initialized_Beans_Notes.md).

## 4. Summary

| Topic | Remember |
|---|---|
| DI | do not `new` your dependencies, receive them (DIP) |
| Best style | **constructor injection** with `final` fields |
| Circular dependency | refactor first; `@Lazy`; `@PostConstruct` setter |
| Many beans of one type | `@Primary` (default) or `@Qualifier` (explicit) |

**In simple words:** instead of the class buying its own tools, Spring hands them over when the object is born (constructor). That keeps classes easy to test and swap. If two tools fit, you tell Spring which one is the default (`@Primary`) or name it (`@Qualifier`).

---

<!-- nav -->
⬅ [05 Spring Boot – Bean and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/05_Bean_and_its_Lifecycle_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [07 Spring Boot – Bean Scope](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/07_Bean_Scope_Notes.md) ➡
<!-- nav -->
