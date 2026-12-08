# Spring Boot – Bean Scope (Spring Boot #7)

<!-- nav -->
⬅ [06 Spring Boot – Dependency Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/06_Dependency_Injection_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [08 Spring Boot – Dynamic Initialized Beans](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/08_Dynamic_initialized_Beans_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1mx9uh0eNiRpL-PRKSm-l3cJi4AITQ_HL/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/1NdatPKCp-_oj2SWu-wjlEqsuH6FN4OjB/view?usp=drive_link (it also lists the fifth scope, Application).

**Scope** answers: *how many objects of this bean are created, and for how long does each live?*

![Scopes](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/07_Bean_Scope_Notes-01.png)

| Scope | Instances | Created |
|---|---|---|
| **Singleton** (default) | 1 per IoC container | eagerly at startup |
| **Prototype** | a new one every time it is requested | lazily |
| **Request** | 1 per HTTP request | lazily |
| **Session** | 1 per HTTP session | lazily |
| **Application** | 1 per `ServletContext` | lazily |

## 1. Singleton

- **Default scope.**
- **Only 1 instance per IoC container.**
- **Eagerly initialised** by the IoC container: at application startup the object gets created.

```java
@Component
@Scope(ConfigurableBeanFactory.SCOPE_SINGLETON)    // same as not writing anything
public class User {

    public User() {
        System.out.println("User initialization");
    }

    @PostConstruct
    public void init() {
        System.out.println("User object hashCode: " + this.hashCode());
    }
}
```

Two controllers that both `@Autowired User user`:

```java
@RestController
@RequestMapping(value = "/api/")
public class TestController1 {

    @Autowired
    User user;

    public TestController1() { System.out.println("TestController1 instance initialization"); }

    @PostConstruct
    public void init() {
        System.out.println("TestController1 object hashCode: " + this.hashCode()
                + " User object hashCode: " + user.hashCode());
    }

    @GetMapping(path = "/fetchUser")
    public ResponseEntity<String> getUserDetails() {
        System.out.println("fetchUser api invoked");
        return ResponseEntity.status(HttpStatus.OK).body("");
    }
}
```

Console at startup (before any request is made):

```
User initialization
User object hashCode: 1140202235
TestController1 object hashCode: 1046302571 User object hashCode: 1140202235
TestController2 instance initialization
TestController2 object hashCode: 1525241607 User object hashCode: 1140202235
```

**The same `User` hash code in both controllers: one shared object.** Singleton beans must therefore be **stateless or thread-safe**, because every request thread uses the same instance.

(Verified by running: `getBean` twice returns the same object, and the constructor runs once at startup.)

## 2. Prototype

- **Each time a new object is created.**
- **Lazily initialised:** the object is created only when it is required.

```java
@Component
@Scope(ConfigurableBeanFactory.SCOPE_PROTOTYPE)     // or @Scope("prototype")
public class Student {

    public Student() { System.out.println("Student instance initialization"); }

    @PostConstruct
    public void init() {
        System.out.println("Student object hashCode: " + this.hashCode());
    }
}
```

Injected into a singleton controller together with a singleton `User`:

```
Student instance initialization
User initialization
User object hashCode: 1510009630
Student object hashCode: 2092450685 User object hashCode: 1510009630     <- injected once when the controller was built
```

Each class that injects the prototype bean (or each `ApplicationContext.getBean(Student.class)` call) gets a **different** object, while the singleton `User` stays the same. (Verified: two `getBean` calls give two different objects, and nothing is created at startup if nobody asks.)

> **Trap:** a prototype injected into a singleton is injected **only once**, when the singleton is created. The singleton then keeps that same prototype object forever. To get a fresh one on each use, ask the context (`ObjectProvider<Student>`, `ApplicationContext.getBean`) or use a scoped proxy.

Also note Spring does **not** call `@PreDestroy` on prototype beans; their destruction is your responsibility.

## 3. Request

- A **new object is created for each HTTP request.**
- **Lazily initialised.**

```java
@Component
@Scope(value = "request")
public class User {

    public User() { System.out.println("User initialization"); }

    @PostConstruct
    public void init() {
        System.out.println("User object hashCode: " + this.hashCode());
    }
}
```

Hitting `localhost:8090/api/fetchUser` two times logs two different `User` objects (two hash codes). `User` is created for every request, as the log line `fetchUser api invoked` shows each time.

### The problem: request bean inside a singleton

```java
@RestController
@Scope("singleton")
@RequestMapping(value = "/api/")
public class TestController1 {

    @Autowired
    User user;                 // User is request scoped

    @PostConstruct
    public void init() {
        System.out.println("TestController1 object hashCode: " + this.hashCode()
                + " User object hashCode: " + user.hashCode());
    }
}
```

The application **fails to start:** `Exception encountered during context initialization ... Error creating bean with name 'testController1': Unsatisfied dependency ...`.

**Why:** Spring creates a request scope bean **only when there is an active HTTP request** present. The singleton controller is **eagerly initialised at startup**, and at that time there is no active HTTP request in the current thread, so it cannot create a `User` bean.

### The fix: scoped proxy

```java
@Component
@Scope(value = "request", proxyMode = ScopedProxyMode.TARGET_CLASS)
public class User {
    // ...
    public void dummyMethod() { }
}
```

Now the singleton gets a **proxy** of `User` (at startup no real `User` is created: the log shows only `TestController1 instance initialization`). On every call to `fetchUser`, the proxy routes the call to the `User` of the **current request** (the log then shows `User initialization` and a new hash code per request).

(`@RequestScope` is a shortcut annotation which already includes the proxy.)

## 4. Session

- A **new object is created for each HTTP session.**
- **Lazily initialised.**
- When the user accesses any endpoint, the session is created.
- It **remains active until it expires.**

```java
@RestController
@Scope(value = "session")
@RequestMapping(value = "/api/")
public class TestController1 {

    @Autowired
    User user;

    public TestController1() { System.out.println("TestController1 instance initialization"); }

    @PostConstruct
    public void init() {
        System.out.println("TestController1 object hashCode: " + this.hashCode()
                + " User object hashCode: " + user.hashCode());
    }

    @GetMapping(path = "/fetchUser")
    public ResponseEntity<String> getUserDetails() {
        System.out.println("fetchUser api invoked");
        return ResponseEntity.status(HttpStatus.OK).body("");
    }

    @GetMapping(path = "/logout")
    public ResponseEntity<String> logout(HttpServletRequest request) {
        System.out.println("end the session");
        HttpSession session = request.getSession();
        session.invalidate();
        return ResponseEntity.status(HttpStatus.OK).body("");
    }
}
```

Experiment (4 steps):

1. `/fetchUser` from a browser: session created, `TestController1` and `User` created.
2. `/fetchUser` again from the **same browser:** same session, **same objects** (no new initialisation, only `fetchUser api invoked`).
3. `/logout`: the session is invalidated (`end the session`).
4. `/fetchUser` again: a **new session** starts, so new `TestController1` and `User` objects with new hash codes.

(Another browser or an incognito window has its own session and its own objects.)

## 5. Application

- **Multiple IoC containers will run, but one object is shared across all of them.**
- It is bound to the `ServletContext`, whose lifetime is the whole web application.
- `@Scope("application")` (or `@ApplicationScope`).

For a normal Spring Boot app there is a single container, so `application` behaves like `singleton`. The difference appears only when several Spring containers live in one web application (like a root and child contexts).

## 6. When to use which

| Scope | Use for | Be careful |
|---|---|---|
| singleton | services, repositories, stateless helpers | no per-user state in fields |
| prototype | stateful helper objects, one per use | injected into a singleton it is injected once |
| request | per-request data (request id, current user info) | needs `proxyMode` when injected into singletons |
| session | per-user shopping cart / login data | memory grows with sessions |
| application | data shared by the whole web app | thread-safety |

**In simple words:** scope is the "how many copies, and for how long" rule. One shared copy (singleton), a fresh copy each time (prototype), one per page request, one per logged-in visitor (session), or one for the whole app.

---

<!-- nav -->
⬅ [06 Spring Boot – Dependency Injection](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/06_Dependency_Injection_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [08 Spring Boot – Dynamic Initialized Beans](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/08_Dynamic_initialized_Beans_Notes.md) ➡
<!-- nav -->
