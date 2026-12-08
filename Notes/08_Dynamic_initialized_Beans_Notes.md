# Spring Boot – Dynamic Initialized Beans (Spring Boot #8)

<!-- nav -->
⬅ [07 Spring Boot – Bean Scope](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/07_Bean_Scope_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [09 Spring Boot – @ConditionalOnProperty](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/09_ConditionalOnProperty_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1_Hlhchrear_5K_9-nngMqMTQyyUVTH1i/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/1I0mxDg8TNkfYasiCcDqSY8pev5gXKliN/view?usp=drive_link.

Question: we have an interface with more than one implementation. How do we decide **which implementation becomes the bean**, in a **dynamic** way (by configuration) instead of hard coding?

## 1. The unsatisfied dependency problem

```java
public interface Order {
    void createOrder();
}

@Component
public class OnlineOrder implements Order {
    public OnlineOrder() { System.out.println("Online Order Initialized"); }

    public void createOrder() { System.out.println("created Online Order"); }
}

@Component
public class OfflineOrder implements Order {
    public OfflineOrder() { System.out.println("Offline Order Initialized"); }

    public void createOrder() { System.out.println("created Offline Order"); }
}
```

```java
@RestController
@RequestMapping(value = "/api")
public class User {

    @Autowired
    Order order;                       // which implementation?

    @PostMapping("/createOrder")
    public ResponseEntity<String> createOrder() {
        order.createOrder();
        return ResponseEntity.ok("");
    }
}
```

```
UnsatisfiedDependencyException: Error creating bean with name 'user'
```

Two beans of the type `Order` exist, Spring cannot choose (see [06 Dependency Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/06_Dependency_Injection_Notes.md)). `@Primary` would fix it but it is **static**, decided at compile time. Two dynamic solutions follow.

![Dynamic bean](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/08_Dynamic_initialized_Beans_Notes-01.png)

## 2. 1st solution: inject both with `@Qualifier` and choose at run time

Both beans are created, each has a name, and the code decides per request:

```java
@Component("onlineOrderObject")
public class OnlineOrder implements Order { ... }

@Component("offlineOrderObject")
public class OfflineOrder implements Order { ... }
```

```java
@RestController
@RequestMapping(value = "/api")
public class User {

    @Qualifier("onlineOrderObject")
    @Autowired
    Order onlineOrderObject;

    @Qualifier("offlineOrderObject")
    @Autowired
    Order offlineOrderObject;

    @PostMapping("/createOrder")
    public ResponseEntity<String> createOrder(@RequestParam boolean isOnlineOrder) {
        if (isOnlineOrder) {
            onlineOrderObject.createOrder();
        } else {
            offlineOrderObject.createOrder();
        }
        return ResponseEntity.ok("");
    }
}
```

The choice happens **per request**, from the request parameter. Both objects exist the whole time.

## 3. 2nd solution: create only one bean using `@Bean` and a property

Remove `@Component` from the two implementations and let a configuration method return the right one:

```java
@Configuration
public class AppConfig {

    @Bean
    public Order createOrderBean(@Value("${isOnlineOrder}") boolean isOnlineOrder) {
        if (isOnlineOrder) {
            return new OnlineOrder();
        } else {
            return new OfflineOrder();
        }
    }
}
```

`application.properties`:

```properties
isOnlineOrder=false
```

Startup output with `false`:

```
Offline Order Initialized
```

Only the `OfflineOrder` object exists. A call to `http://localhost:8090/api/createOrder` prints `created Offline Order`. Change the property to `true` and restart: the `OnlineOrder` is the bean.

The controller now simply has `@Autowired Order order;` and does not know or care which implementation it has.

## 4. `@Value`

`@Value` is used to **inject values from various sources**: a property file, environment variables, or inline literals.

**Inline literal**

```java
@Bean
public Order createOrderBean(@Value("false") boolean isOnlineOrder) {
    if (isOnlineOrder) {
        return new OnlineOrder();
    } else {
        return new OfflineOrder();
    }
}
```

**From a property file / environment variable**

```java
@Value("${isOnlineOrder}")                 // from application.properties or an environment variable
@Value("${isOnlineOrder:false}")           // with a default when the property is missing
```

(Spring converts the string `"false"` into the `boolean` for you. A missing property without a default fails at startup.)

## 5. Comparing the two solutions

| | 1st: both beans + `@Qualifier` | 2nd: one bean via `@Bean` + `@Value` |
|---|---|---|
| Objects created | both | only the selected one |
| When decided | each request (run time) | at application startup |
| Change without restart | yes (request parameter) | no, restart needed |
| Memory | both in memory | only one |
| Use when | the caller decides every time | the **environment / configuration** decides (for example a feature switch) |

**In simple words:** you have two cooks (online order, offline order). Either keep both in the kitchen and pick one for each customer, or look at a switch in the config file at opening time and hire only one cook for the day.

---

<!-- nav -->
⬅ [07 Spring Boot – Bean Scope](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/07_Bean_Scope_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [09 Spring Boot – @ConditionalOnProperty](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/09_ConditionalOnProperty_Notes.md) ➡
<!-- nav -->
