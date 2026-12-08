# Spring Boot – Profiles (Spring Boot #10)

<!-- nav -->
⬅ [09 Spring Boot – @ConditionalOnProperty](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/09_ConditionalOnProperty_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [11 Spring Boot – AOP (Aspect Oriented Programming)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1zTdvVUDWwL0QQ48RJ0jLmVRde29W5GXu/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/1Y1FF8szVjoqEW8-GhpBThvxuYhhf4aLk/view?usp=drive_link.

## 1. Why profiles

The same application runs in different environments, and each has **different configuration:**

| Environment | Where it runs | DB credentials |
|---|---|---|
| **Dev** | local machine | `username: devUsername`, `password: devPassword` |
| **QA / Stage** | stage machine | `username: qaUsername`, `password: qaPassword` |
| **Prod** | live / production | `username: prodUsername`, `password: prodPassword` |

`username` and `password` are just one example. Many other configurations differ per environment:

- URL and port number
- Connection timeout values
- Request timeout values
- Throttle values
- Retry values, etc.

We put configuration in `application.properties`. **But how do we handle different environment configurations? That is where profiling comes into the picture.**

## 2. Profile specific property files

```
application.properties              <- default, always loaded
application-dev.properties
application-qa.properties
application-prod.properties         <- application-{profile}.properties
```

```properties
# application.properties
username=defaultUsername
password=defaultPassword
```

```properties
# application-prod.properties
username=prodUsername
password=prodPassword
```

```java
@Component
public class MySQLConnection {

    @Value("${username}")
    String username;

    @Value("${password}")
    String password;

    @PostConstruct
    public void init() {
        System.out.println("username: " + username + " password: " + password);
    }
}
```

![Profile](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/10_Profile_Notes-01.png)

During application startup, we tell Spring Boot which profile to pick using **`spring.profiles.active`**:

```properties
# application.properties
spring.profiles.active=prod
```

`application.properties` is loaded first, then `application-prod.properties` is loaded on top and **overrides** the keys that exist in both. Keys only present in the default file stay as they are. The `dev` and `qa` files are ignored.

### Passing the profile at startup

We can pass the value of `spring.profiles.active` when the application starts, without editing the file:

```bash
mvn spring-boot:run -Dspring-boot.run.profiles=prod
```

or in the jar form (works for any Spring Boot app):

```bash
java -jar app.jar --spring.profiles.active=prod
SPRING_PROFILES_ACTIVE=prod java -jar app.jar        # environment variable
```

Or add it in `pom.xml` under a Maven profile and activate that Maven profile:

```xml
<profiles>
    <profile>
        <id>production</id>
        <properties>
            <spring-boot.run.profiles>prod</spring-boot.run.profiles>
        </properties>
    </profile>
</profiles>
```

```bash
mvn spring-boot:run -Pproduction
```

Running `mvn spring-boot:run` with nothing gives the default configuration (`username=defaultUsername`).

### Multiple profiles at a time

We can also set **multiple profiles at a time**:

```properties
spring.profiles.active=prod,qa
```

(Later profiles in the list override earlier ones when a key exists in both.)

## 3. `@Profile` annotation

Profiles can also decide **which beans exist.** Using `@Profile`, we tell Spring Boot to **create the bean only when a particular profile is set:**

```java
@Component
@Profile("prod")
public class MySQLConnection { ... }
```

(`@Profile({"dev", "qa"})` for several profiles, `@Profile("!prod")` for "every profile except prod".)

### Back to the earlier question

*You have 2 applications and 1 common code base. How do you make sure a bean is created for only 1 application, not the other?*

```java
// common code base
@Component
@Profile("app1")
public class NoSQLConnection {

    @Value("${username}")
    String username;

    @Value("${password}")
    String password;

    @PostConstruct
    public void init() {
        System.out.println("NoSQL username: " + username + " password: " + password);
    }
}
```

```properties
# Application1 (application.properties)
spring.profiles.active=app1

# Application2 (application.properties)
spring.profiles.active=app2
```

`NoSQLConnection` is created in Application1 only. Application2 never builds it.

## 4. `@Profile` vs `@ConditionalOnProperty`

| | `@Profile` | `@ConditionalOnProperty` |
|---|---|---|
| Decides on | the **active profile name** | the **value of any property** |
| Typical use | whole environment (dev / qa / prod), or app identity | one feature toggle |
| Config files | brings its own `application-{profile}.properties` | nothing extra |

**In simple words:** a profile is a named set of settings for one environment. Tell Spring "today we are `prod`" and it loads the default config, lays the prod config on top, and builds only the beans marked for prod.

---

<!-- nav -->
⬅ [09 Spring Boot – @ConditionalOnProperty](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/09_ConditionalOnProperty_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [11 Spring Boot – AOP (Aspect Oriented Programming)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md) ➡
<!-- nav -->
