# Spring Boot – Introduction: Servlets, Spring, Spring MVC and Spring Boot (Spring Boot #1)

<!-- nav -->
[Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [02 Spring Boot – Project Setup and Layered Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/02_Setup_and_Layered_Architecture_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/1J-RxhAg6gQXthbfcB2HOYIwOIt3qcji2/view?usp=drive_link

Before we talk about Spring or Spring Boot, we first need to understand the **Servlet** and the **Servlet Container**. Every later topic is the answer to a problem you will see here.

![Evolution](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/01_Introduction_Notes-03.png)

## 1. Servlet and Servlet Container

- Servlets provide the **foundation for building web applications** in Java.
- A **Servlet** is a Java class which **handles a client request, processes it and returns the response.**
- A **Servlet Container** (for example **Tomcat**) is what **manages the servlets**: it creates them, calls them and controls their lifecycle. Our application is deployed inside it.
- **`web.xml`** is the configuration file the container reads to decide **which servlet to invoke** for which URL (the servlet mappings).

![Servlet flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/01_Introduction_Notes-01.png)

### Servlet code

```java
public class DemoServlet1 extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response) {
        String requestPathInfo = request.getPathInfo();

        if (requestPathInfo.equals("/")) {
            // do something
        } else if (requestPathInfo.equals("/firstendpoint")) {
            // do something
        } else if (requestPathInfo.equals("/secondendpoint")) {
            // do something
        }
    }

    @Override
    protected void doPut(HttpServletRequest request, HttpServletResponse response) {
        // do something
    }
}
```

### Mapping in `web.xml`

```xml
<servlet>
    <servlet-name>DemoServlet1</servlet-name>
    <servlet-class>DemoServlet1</servlet-class>
</servlet>
<servlet-mapping>
    <servlet-name>DemoServlet1</servlet-name>
    <url-pattern>/demoservletone</url-pattern>
    <url-pattern>/demoservletone/firstendpoint</url-pattern>
    <url-pattern>/demoservletone/secondendpoint</url-pattern>
</servlet-mapping>

<!-- my second servlet configuration below -->
<servlet>
    <servlet-name>DemoServlet2</servlet-name>
    <servlet-class>DemoServlet2</servlet-class>
</servlet>
<servlet-mapping>
    <servlet-name>DemoServlet2</servlet-name>
    <url-pattern>/demoservlettwo</url-pattern>
</servlet-mapping>
```

Servlet 2 can also be mapped with an annotation instead of XML:

```java
@WebServlet("/demoservlettwo/*")
public class DemoServlet2 extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response) {
        // do something
    }

    @Override
    protected void doPut(HttpServletRequest request, HttpServletResponse response) {
        // do something
    }
}
```

**In simple words:** Tomcat is a waiter. It takes the order (request), looks in the `web.xml` menu to see which kitchen (servlet) cooks it, and brings the dish (response) back. You write the kitchens, the container runs everything else.

## 2. Challenges with Servlets, and how Spring solves them

| Challenge with Servlets | How the Spring Framework solves it |
|---|---|
| **`web.xml` grows too big** over time and becomes very difficult to manage and understand | **Annotation based configuration**, no `web.xml` |
| **Servlets depend on the container** to create their objects and maintain their lifecycle | **Inversion of Control (IoC):** a more flexible way to manage object dependencies and lifecycle, through **Dependency Injection** |
| **Unit testing is much harder:** object creation depends on the container, so mocking is not easy | Dependency Injection makes unit testing very easy |
| **REST APIs are difficult to manage:** handling different HTTP methods, request parameters and path mapping makes the code hard to understand | **Spring MVC** gives an organised approach to handle requests and makes it easy to build RESTful APIs |

There are many other areas where Spring makes the developer's life easy, such as integration with Hibernate, adding security, and so on.

**The most important feature of Spring is Dependency Injection, also called Inversion of Control (IoC).**

### Example without Dependency Injection

```java
public class Payment {

    User sender = new User();

    void getSenderDetails(String userID) {
        sender.getUserDetails(userID);
    }
}

public class User {

    public void getUserDetails(String id) {
        // do something
    }
}
```

`Payment` creates the `User` object itself. That causes one major problem: **tight coupling.** `Payment` is tightly coupled with `User`.

How?

- Suppose I want to write unit tests for `Payment.getSenderDetails()`. I **cannot easily mock** the `User` object, because `Payment` creates a new one itself, so the real `User` method is invoked too.
- Suppose in future we have different types of user like `Admin`, `Member`. With this code I **cannot change the user dynamically**, it is fixed at `new User()`.

### Example with Dependency Injection

```java
@Component
public class Payment {

    @Autowired
    User sender;

    void getSenderDetails(String userID) {
        sender.getUserDetails(userID);
    }
}

@Component
public class User {

    public void getUserDetails(String id) {
        // do something
    }
}
```

- **`@Component`** tells Spring: "you have to **manage** this class (this bean)."
- **`@Autowired`** tells Spring: "**resolve and add** this object dependency here."

`Payment` no longer decides how `User` is made. In a test we can hand it a mock; in production Spring can hand it an `Admin` or a `Member`.

**In simple words:** do not build your own tools in the middle of the work. Ask for them ("I need a `User`") and let Spring hand them over.

### Integrations

The other big strength is the **huge number of integrations** with other frameworks, so developers can pick the combination that best fits their requirement:

- Unit testing frameworks such as JUnit and Mockito
- Data access: Hibernate, JDBC, JPA, and so on
- Asynchronous programming
- Caching, messaging, security, and more

## 3. How Spring MVC handles a request

![Spring MVC flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/01_Introduction_Notes-02.png)

1. **Choose the controller:** the `DispatcherServlet` (the single front controller; every request goes through it) uses **HandlerMapping** to find the right controller for the URL.
2. **Create an instance** of that controller, together with its dependencies.
3. **Invoke** the controller method (the respective API gets invoked).
4. The **response** goes back to the client.

### What a Spring MVC project needed (before Boot)

**`pom.xml`**: every dependency added separately, and we must choose compatible versions ourselves:

```xml
<groupId>com.conceptandcoding</groupId>
<artifactId>learningspringboot</artifactId>
<description>project for learning springboot</description>

<dependency>
    <groupId>org.springframework</groupId>
    <artifactId>spring-webmvc</artifactId>
    <version>6.1.4</version>
</dependency>
<dependency>
    <groupId>javax.servlet</groupId>
    <artifactId>servlet-api</artifactId>
</dependency>
<dependency>
    <groupId>junit</groupId>
    <artifactId>junit</artifactId>
    <version>4.13.2</version>
    <scope>test</scope>
</dependency>
```

**Controller class**

```java
@Controller
@RequestMapping("/paymentapi")
public class PaymentController {

    @Autowired
    PaymentDAO paymentService;

    @GetMapping("/payment")
    public String getPaymentDetails() {
        return paymentService.getDetails();
    }
}
```

**Config class**

```java
@Configuration
@EnableWebMvc
@ComponentScan(basePackages = "com.conceptandcoding")
public class AppConfig {
    // add configuration here if required
}
```

**Dispatcher Servlet class** (this replaces `web.xml`)

```java
public class MyApplicationInitializer
        extends AbstractAnnotationConfigDispatcherServletInitializer {

    @Override
    protected Class<?>[] getRootConfigClasses() {
        return null;
    }

    @Override
    protected Class<?>[] getServletConfigClasses() {
        return new Class[]{AppConfig.class};
    }

    @Override
    protected String[] getServletMappings() {
        return new String[]{"/"};
    }
}
```

Then the app is built into a **WAR** and deployed to a Tomcat we install ourselves.

## 4. Challenges with Spring MVC, and how Spring Boot solves them

### 4.1 Dependency management

No need to add the different dependencies separately and worry about their **compatible versions.** The **parent POM** manages the versions and the **starters** bring a whole group of libraries.

```xml
<parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.2.3</version>
    <relativePath/> <!-- lookup parent from repository -->
</parent>

<groupId>com.conceptandcoding</groupId>
<artifactId>learningspringboot</artifactId>
<version>0.0.1-SNAPSHOT</version>
<name>springboot application</name>
<description>project for learning springboot</description>

<properties>
    <java.version>17</java.version>
</properties>

<dependencies>
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-test</artifactId>
        <scope>test</scope>
    </dependency>
</dependencies>
```

1. `<parent>`: `spring-boot-starter-parent` 3.2.3. The `<relativePath/>` is empty, which means "look up the parent from the repository".
2. `<properties>`: for example `<java.version>17</java.version>`.
3. **`spring-boot-starter-web`**: to create REST APIs and web apps. It automatically adds (1) **Spring MVC** (to create APIs and controllers), (2) **Tomcat server** (runs your app automatically), (3) **REST API support**, (4) **JSON support** using Jackson.
4. **`spring-boot-starter-test`**: to write test cases.

Both dependencies are written inside the `pom.xml` file (Maven projects).

### 4.2 Auto configuration

No need to configure `DispatcherServlet`, `AppConfig`, `@EnableWebMvc`, `@ComponentScan` ourselves. **Spring Boot adds them internally by default.**

```java
@SpringBootApplication
public class SpringbootApplication {

    public static void main(String[] args) {
        SpringApplication.run(SpringbootApplication.class, args);
    }
}
```

### 4.3 Embedded server

In a traditional Spring MVC application we must **build a WAR file** (a packaged file containing the application's classes, JSP pages, configuration files and dependencies) and then **deploy it to a servlet container like Tomcat.**

In Spring Boot the servlet container is **already embedded.** We do not have to do any of that, **just run the application.**

## 5. So, what is Spring Boot?

- It provides a **quick way to create a production ready application.**
- It is **based on the Spring Framework.**
- It supports **"Convention over Configuration"**: use default values for configuration, and if the developer does not want the convention (the way something is normally done), they can **override it.**
- It also helps to **run an application as quickly as possible.**

### Hello world

```java
@SpringBootApplication
public class SpringbootApplication {

    public static void main(String[] args) {
        SpringApplication.run(SpringbootApplication.class, args);
    }
}
```

```java
@RestController
@RequestMapping("/myapi")
public class MyController {

    @GetMapping("/firstapi")
    public String getData() {
        return "Hello from concept and coding";
    }
}
```

Open `localhost:8080/myapi/firstapi` and the browser shows:

```
Hello from concept and coding
```

**In simple words:** Servlets made you build everything by hand. Spring gave you ready-made parts (IoC, MVC) but you still had to assemble them. Spring Boot assembles them for you with sensible defaults, and even ships the web server inside the jar.

---

<!-- nav -->
[Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [02 Spring Boot – Project Setup and Layered Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/02_Setup_and_Layered_Architecture_Notes.md) ➡
<!-- nav -->
