# Spring Boot – Bean and its Lifecycle (Spring Boot #5)

<!-- nav -->
⬅ [04 Spring Boot – Web Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/04_Annotations_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [06 Spring Boot – Dependency Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/06_Dependency_Injection_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1wsbMfoGdqbyNT725zZqhxLT5PSQJBcPc/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/1Gf55XqAlBIrpHsm-rbbSDdQJobkipUEX/view?usp=drive_link.

## 1. What is a bean?

In simple terms, **a bean is a Java object which is managed by the Spring container** (also known as the **IoC container**).

The **IoC container contains all the beans** which get created, **and also manages them.**

### How to create a bean?

Two ways: the **`@Component`** annotation and the **`@Bean`** annotation.

### 1.1 Using `@Component`

- `@Component` follows the **"convention over configuration"** approach: Spring Boot tries to auto configure based on conventions, reducing the need for explicit configuration.
- `@Controller`, `@Service`, `@Repository` etc. are all internally `@Component`: they tell Spring to create a bean and manage it.

```java
@Component
public class User {

    String username;
    String email;

    // getters and setters
    public String getUsername() { return username; }
    public void setUsername(String username) { this.username = username; }
    public String getEmail() { return email; }
    public void setEmail(String email) { this.email = email; }
}
```

Spring Boot internally calls **`new User()`** to create the instance of this class, so it needs a **no-arg (default) constructor.**

**What if the class has only an argument constructor?**

```java
@Component
public class User {

    String username;
    String email;

    public User(String username, String email) {
        this.username = username;
        this.email = email;
    }
    // getters and setters
}
```

The application **fails to start:**

```
***************************
APPLICATION FAILED TO START
***************************
```

**Why:** Spring Boot does not know **what to pass** in these constructor parameters (`String` is not a bean it manages). (If the constructor parameters were themselves beans, Spring would inject them. It is plain `String` values that it cannot invent.)

### 1.2 Using `@Bean`

`@Bean` comes into the picture where **we provide the configuration details** and tell Spring Boot to use them while creating the bean. It is placed on a method inside a `@Configuration` class:

```java
@Configuration
public class AppConfig {

    @Bean
    public User createUserBean() {
        return new User("defaultusername", "defaultemail");
    }
}
```

(here `User` has no `@Component`, it is a plain class with the argument constructor.)

If we add **two** `@Bean` methods returning the same type, Spring creates **2 beans** of it:

```java
@Configuration
public class AppConfig {

    @Bean
    public User createUserBean() {
        return new User("defaultusername", "defaultemail");
    }

    @Bean
    public User createAnotherUserBean() {
        return new User("anotherUsername", "anotheremail");
    }
}
```

(Injecting `User` by type then becomes ambiguous; how to pick one is covered in [06 Dependency Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/06_Dependency_Injection_Notes.md).)

| | `@Component` | `@Bean` |
|---|---|---|
| Put on | the **class** | a **method** in a `@Configuration` class |
| Object creation | Spring calls the (default) constructor | **you** write `new ...` and configure it |
| Use for | your own classes | third party classes, or objects needing custom setup |

## 2. Two questions

1. How does Spring Boot **find** these beans?
2. At what **time** do these beans get created?

### 2.1 How Spring Boot finds beans

1. **`@ComponentScan`**: scans the specified package and sub-packages for classes annotated with `@Component`, `@Service`, etc.

```java
@SpringBootApplication
@ComponentScan(basePackages = "com.conceptandcoding.learningspringboot")
public class SpringbootApplication {

    public static void main(String[] args) {
        SpringApplication.run(SpringbootApplication.class, args);
    }
}
```

(`@SpringBootApplication` already includes `@ComponentScan` for the package of the main class and its sub-packages.)

2. Through **explicit definition** of a bean using `@Bean` inside a `@Configuration` class.

### 2.2 When are beans created: eager and lazy

| Eager | Lazy |
|---|---|
| Some beans are created **when we start up the application** | Some beans are created **only when they are actually needed** |
| e.g. beans with **Singleton** scope (the default) | e.g. beans with scope like **Prototype**, and beans with the **`@Lazy`** annotation |

```java
@Lazy
@Component
public class Order {

    public Order() {
        System.out.println("initializing Order");
    }
}
```

With `@Lazy`, `initializing Order` is not printed at startup; it appears only when something first asks for the `Order` bean.

## 3. Lifecycle of a bean

![Bean lifecycle](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/05_Bean_and_its_Lifecycle_Notes-01.png)

**Step 1: invoke the IoC container.** During application startup Spring Boot invokes the IoC container (`ApplicationContext` provides the implementation of the IoC container). The container uses the **configuration and `@ComponentScan`** to find the classes for which beans need to be created. (You can see it in the startup log: Tomcat starts, then `Root WebApplicationContext: initialization completed`.)

**Step 2: construct the beans** (the constructor runs):

```java
@Component
public class User {
    public User() {
        System.out.println("initializing user");
    }
}
```

**Step 3: inject the dependencies into the constructed bean.**

- For `@Autowired`, Spring **first looks for a bean of the required type**; if a bean is found, it injects it.
- Different ways of injection: **constructor injection, setter injection, field injection** (each one and which to use is in [06 Dependency Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/06_Dependency_Injection_Notes.md)).
- If the needed class is itself a managed bean (`@Component`) it is created first and then injected. In the example, `Order` needs `User`:

```java
@Component
public class User {
    public User() { System.out.println("initializing user"); }
}

@Lazy
@Component
public class Order {

    @Autowired
    User user;

    public Order() { System.out.println("Lazy: initializing Order"); }
}
```

**Step 4: perform any task before the bean is used** with `@PostConstruct`:

```java
@Component
public class User {

    @Autowired
    Order order;

    @PostConstruct
    public void initialize() {
        System.out.println("Bean has been constructed and dependencies have been injected");
    }

    public User() {
        System.out.println("initializing user");
    }
}
```

The order of the output: constructor first (`initializing user`), then dependencies are injected, then `@PostConstruct` (`Bean has been constructed...`).

**Step 5: use the bean** in your application: you invoke its methods to perform business logic.

**Step 6: perform any task before the bean is destroyed** with `@PreDestroy`. It runs when the application context closes (for example, `context.close()` or the app being shut down):

```java
@SpringBootApplication
public class SpringbootApplication {

    public static void main(String[] args) {
        ConfigurableApplicationContext context =
                SpringApplication.run(SpringbootApplication.class, args);
        // context.close() triggers @PreDestroy of singleton beans
    }
}

@Component
public class User {

    @PostConstruct
    public void initialize() { System.out.println("Post Construct initiated"); }

    @PreDestroy
    public void preDestroy() { System.out.println("Bean is about to destroy, in PreDestroy method"); }

    public User() { System.out.println("initializing user"); }
}
```

**Step 7: the bean is destroyed.**

Complete order: **constructor, injection, `@PostConstruct`, (use), `@PreDestroy`, destroy.**

(In Spring Boot 3 / Jakarta EE the annotations are `jakarta.annotation.PostConstruct` and `jakarta.annotation.PreDestroy`; older projects used `javax.annotation`.)

**In simple words:** a bean is an object that Spring builds and looks after. You say how to build it (`@Component` for your class, `@Bean` for a recipe), Spring builds it at startup (or on first use if `@Lazy`), hands it its helpers, lets you run a "ready" hook, and a "goodbye" hook when the app shuts down.

---

<!-- nav -->
⬅ [04 Spring Boot – Web Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/04_Annotations_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [06 Spring Boot – Dependency Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/06_Dependency_Injection_Notes.md) ➡
<!-- nav -->
