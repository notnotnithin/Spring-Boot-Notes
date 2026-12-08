# Spring Boot – @ConditionalOnProperty (Spring Boot #9)

<!-- nav -->
⬅ [08 Spring Boot – Dynamic Initialized Beans](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/08_Dynamic_initialized_Beans_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [10 Spring Boot – Profiles](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/10_Profile_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1biUukaclNSM6yWQiNDUPzU5OCPuzhcQI/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/1WCnayljjpiTAxy_nB9y3qHt5lEFIM3wr/view?usp=drive_link.

**`@ConditionalOnProperty`: a bean is created conditionally** (a bean can be created or not), depending on a property in the configuration.

## 1. The behaviour we already know

```java
@Component
public class NoSQLConnection {
    public NoSQLConnection() {
        System.out.println("initialization of NoSQLConnection Bean");
    }
}

@Component
public class MySQLConnection {
    public MySQLConnection() {
        System.out.println("initialization of MySQLConnection Bean");
    }
}

@Component
public class DBConnection {

    @Autowired
    MySQLConnection mysqlCon;

    @Autowired
    NoSQLConnection noSQLCon;

    @PostConstruct
    public void init() {
        System.out.println("DB connection bean created with dependencies below:");
        System.out.println("is MySQLConnection object Null: " + Objects.isNull(mysqlCon));
        System.out.println("is NoSQLConnection object Null: " + Objects.isNull(noSQLCon));
    }
}
```

Output: both beans are initialised, both flags print `false`. **Every `@Component` is created whether you need it or not.**

## 2. The use cases we cannot handle that way

- **Use case 1:** we want to create **only 1 bean**, either `MySQLConnection` or `NoSQLConnection`.
- **Use case 2:** we have **2 applications sharing the same codebase,** but application 1 needs `NoSQLConnection` (not MySQL) and application 2 needs `MySQLConnection` (not NoSQL). The common code base holds both classes; each application's `pom.xml` brings its own dependencies, so creating the other bean would be a waste or even fail.

**Solution: `@ConditionalOnProperty`.**

![Conditional](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/09_ConditionalOnProperty_Notes-01.png)

## 3. Usage

```java
@Component
@ConditionalOnProperty(prefix = "nosqlconnection",
                       value = "enabled",
                       havingValue = "true",
                       matchIfMissing = false)
public class NoSQLConnection {
    public NoSQLConnection() {
        System.out.println("initialization of NoSQLConnection Bean");
    }
}
```

```java
@Component
@ConditionalOnProperty(prefix = "sqlconnection",
                       value = "enabled",
                       havingValue = "true",
                       matchIfMissing = false)
public class MySQLConnection { ... }
```

`application.properties`:

```properties
sqlconnection.enabled=true
```

The three attributes (plus the optional fourth):

| Attribute | Meaning |
|---|---|
| `prefix` | the property prefix, here `nosqlconnection` |
| `value` (or `name`) | the property name after the prefix, here `enabled`, so the full key is `nosqlconnection.enabled` |
| `havingValue` | the value the property must have for the bean to be created |
| `matchIfMissing` | what to do if the property is **not present at all**: `true` = create the bean anyway, `false` (default) = do not create it |

Result with only `sqlconnection.enabled=true` set: only `MySQLConnection` is initialised; `NoSQLConnection` is skipped.

### The consumer must tolerate the missing bean

If `DBConnection` still has plain `@Autowired NoSQLConnection`, startup fails because the bean does not exist. Mark the optional ones as not required:

```java
@Component
public class DBConnection {

    @Autowired(required = false)
    MySQLConnection mysqlCon;

    @Autowired(required = false)
    NoSQLConnection noSQLCon;

    @PostConstruct
    public void init() {
        System.out.println("DB connection bean created with dependencies below:");
        System.out.println("is MySQLConnection object Null: " + Objects.isNull(mysqlCon));
        System.out.println("is NoSQLConnection object Null: " + Objects.isNull(noSQLCon));
    }
}
```

Output: `is MySQLConnection object Null: false`, `is NoSQLConnection object Null: true`.

(`@Autowired(required = false)`, `Optional<NoSQLConnection>` and `ObjectProvider<NoSQLConnection>` are the three ways to say "optional".)

## 4. Advantages and disadvantages

**Advantages**

1. **Toggling of features** with a property, no code change.
2. **Avoids cluttering the application context** with unnecessary beans.
3. **Saves memory.**
4. **Reduces the application startup time.**

**Disadvantages**

1. **Misconfiguration can happen** (a typo in the property silently switches the bean off).
2. **Code complexity** when over used.
3. **Multiple bean creation with the same configuration brings confusion.**
4. **Complexity in managing** many switches.

**In simple words:** a light switch for beans. `application.properties` says on or off, and Spring only builds the bean when the switch matches.

---

<!-- nav -->
⬅ [08 Spring Boot – Dynamic Initialized Beans](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/08_Dynamic_initialized_Beans_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [10 Spring Boot – Profiles](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/10_Profile_Notes.md) ➡
<!-- nav -->
