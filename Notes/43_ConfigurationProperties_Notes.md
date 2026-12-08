# Spring Boot – @ConfigurationProperties (Spring Boot #43)

<!-- nav -->
⬅ [42 Spring Boot – Actuator](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/42_Actuator_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md)
<!-- nav -->

Source: https://drive.google.com/file/d/1b1u8atXsHyP_cNWyPFV7BP5G8ApI3VPs/view?usp=drive_link. Every example below was run on Spring Boot 3.5 and bound as described (including the validation failure and the constructor binding).

## 1. The problem with `@Value`

`@Value` is good for injecting a **single property,** but it becomes **problematic as the configuration grows:**

```java
@Component
public class DBConnection {

    @Value("${app.username}")
    private String username;

    @Value("${app.password}")
    private String password;

    @Value("${app.db.url}")
    private String dbUrl;
}
```

- **Too much duplication** of `@Value` (every property is repeated with its full key).
- **No way to validate:** for example the password must be present, or its length must be between 10 and 25.
- No grouping, no nested objects, no lists or maps in a clean way.

## 2. `@ConfigurationProperties`

It **maps configuration (from `application.properties`) into a Java object.** It makes the configuration **structured, reusable and validated.**

![Binding](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/43_ConfigurationProperties_Notes-01.png)

```properties
user.name=test_username
user.age=27
user.active=true
```

Binds to:

```java
@Component
@ConfigurationProperties(prefix = "user")
public class UserConfigurations {

    private String name;
    private int age;
    private boolean active;

    // getters and setters
}
```

The properties with the prefix `user.` are bound **by name** into the fields (the binder uses the **setters**). Then we can simply inject `UserConfigurations` and access the properties like Java objects:

```java
@RestController
@RequestMapping("/user")
public class UserController {

    @Autowired
    UserConfigurations userConfigurations;

    @GetMapping("/")
    public void getUserConfig() {
        System.out.println("name: " + userConfigurations.getName());
        System.out.println("Age: " + userConfigurations.getAge());
        System.out.println("is active: " + userConfigurations.isActive());
    }
}
```

> **Gotcha found while running this:** the prefix `user` collides with the JVM's own system property **`user.name`** (the operating system login name). System properties have **higher precedence** than `application.properties`, so `user.name=test_username` in the file was overridden by the OS user name when I ran it. Prefer a prefix of your own, like `app.user`, `myapp.user`, to avoid this.

Relaxed binding: `user.first-name`, `user.firstName`, `USER_FIRSTNAME` (environment variable) and `user.first_name` all bind to the field `firstName`. Kebab case (`first-name`) is the recommended form in property files.

## 3. Nested / complex configuration

```properties
user.name=test_username
user.age=27
user.active=true
user.address.city=myCityName
user.address.country=myCountryName
```

```java
@Component
@ConfigurationProperties(prefix = "user")
public class UserConfigurations {

    private String name;
    private int age;
    private boolean active;
    private AddressConfig address;

    /*
      Why static? Because:
        - Spring creates the UserConfigurations bean (@Component).
        - It sees a field AddressConfig address.
        - The binder uses reflection and tries to instantiate the type AddressConfig
          using the default no-arg constructor.
        - If the class is non-static, there is no default no-arg constructor. By default it adds
          one constructor which takes the outer class as a parameter, like InnerClass(OuterClass obj) { }
        - And since the binder does not find any no-arg constructor, reflection fails, binding fails
          and the address field stays null.
      That is the reason we have to make the nested class static for automatic binding.
    */
    public static class AddressConfig {
        private String city;
        private String country;

        // getters and setters
    }

    // getters and setters
}
```

## 4. Lists

```properties
# List<String>
user.roles[0]=ADMIN
user.roles[1]=EDITOR

# List<Object>
user.course[0].name=Java
user.course[0].enrolled=true
user.course[1].name=Springboot
user.course[1].enrolled=false
```

```java
@Component
@ConfigurationProperties(prefix = "user")
public class UserConfigurations {

    private String name;
    private int age;
    private boolean active;
    private AddressConfig address;
    private List<String> roles;
    private List<Course> course;

    public static class AddressConfig {
        private String city;
        private String country;
        // getters and setters
    }

    public static class Course {
        String name;
        boolean enrolled;
        // getters and setters
    }

    // getters and setters
}
```

```java
System.out.println("Roles: " + userConfigurations.getRoles().get(0) + ":" + userConfigurations.getRoles().get(1));
System.out.println("Courses: " + userConfigurations.getCourse().get(0).getName() + ":"
                               + userConfigurations.getCourse().get(1).getName());
```

(Verified: `roles = [ADMIN, EDITOR]`, `courses = [Java/true, Springboot/false]`. A comma separated value also works for simple lists: `user.roles=ADMIN,EDITOR`.)

## 5. Maps

```properties
# can be used as a nested class and as a Map too
user.preferences.theme=dark
user.preferences.language=en
user.preferences.timezone=IST
```

```java
Map<String, String> preferences;        // configuration as a Map

System.out.println("Preferences: " + userConfigurations.getPreferences().get("theme"));
```

### Map of an object

```properties
# Map<String, Address>
# home   -> { city=Jaipur, country=India }
# office -> { city=Delhi,  country=India }
user.locations.home.city=Jaipur
user.locations.home.country=India

user.locations.office.city=Delhi
user.locations.office.country=India
```

```java
Map<String, AddressConfig> locations;      // map of an object

System.out.println("Location : " + userConfigurations.getLocations().get("home").getCity());
```

(Verified: `preferences = {theme=dark, language=en}` and `locations.home.city = Jaipur`.)

## 6. Validation

Spring Boot **automatically validates the fields after binding, before the app fully starts.**

1. Add the dependency:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-validation</artifactId>
</dependency>
```

2. Add **`@Validated`** on the `@ConfigurationProperties` class.
3. Annotate the fields.

**If any validation fails, the application fails to start up.**

```java
@Component
@ConfigurationProperties(prefix = "user")
@Validated
public class UserConfigurations {

    @NotBlank(message = "name must not be empty")
    private String name;

    @Min(value = 1, message = "Age can not be 0")
    private int age;

    // getters and setters
}
```

```properties
user.name=test_username
user.age=0
user.active=true
```

With `age = 0` the application stops at startup (verified: `ConfigurationPropertiesBindException: Binding validation errors on user`), with the message `Age can not be 0` in the report. This is the fail fast behaviour you want for configuration mistakes.

| Annotation | Description | Example |
|---|---|---|
| `@NotNull` | value cannot be null | `@NotNull String name;` |
| `@NotBlank` | not null and not empty (for `String`) | `@NotBlank String username;` |
| `@NotEmpty` | not null or empty (for `List`, `Map`, etc.) | `@NotEmpty List<String> courses;` |
| `@Min(value)` | minimum value (numeric types) | `@Min(1) int age;` |
| `@Max(value)` | maximum value | `@Max(100) int age;` |
| `@Positive` / `@PositiveOrZero` | must be `> 0` / `>= 0` | `@Positive int retryCount;` |
| `@Negative` / `@NegativeOrZero` | must be `< 0` / `<= 0` | `@Negative int loss;` |
| `@Email` | must be a valid email format | `@Email String email;` |
| `@Pattern(regexp)` | must match the regex | `@Pattern(regexp = "[A-Za-z]*") String userName;` |
| `@AssertTrue` / `@AssertFalse` | must be true / false | `@AssertTrue boolean isActive;` |
| `@Size(min, max)` | length of a string / collection | `@Size(min = 10, max = 25) String password;` |

For nested objects add `@Valid` on the nested field so its constraints are checked too.

## 7. Immutable configuration: constructor binding

The automatic binding above uses **setter methods,** which means the `@ConfigurationProperties` class **cannot be immutable.** How can we make it immutable? **Constructor binding.**

```java
@ConfigurationProperties(prefix = "user")
public class ImmutableUserConfiguration {

    private final String name;
    private final int age;
    private final boolean active;

    ImmutableUserConfiguration(String name, int age, boolean active) {
        this.name = name;
        this.age = age;
        this.active = active;
    }

    public String getName() { return name; }
    public int getAge() { return age; }
    public boolean isActive() { return active; }
}
```

```java
@SpringBootApplication
@ConfigurationPropertiesScan
public class ConfigurationPropertiesApplication {

    public static void main(String[] args) {
        SpringApplication.run(ConfigurationPropertiesApplication.class, args);
    }
}
```

Notice that in the two classes above **we have not provided `@Component`,** and the Spring IoC does not know **what value to pass in the constructor parameters** because there is **no default constructor.** That is why the **bean creation responsibility is given to the configuration binder** (`@ConfigurationPropertiesScan` makes it find and register the class): it invokes the constructor with the **proper property values,** since there is no setter method in an immutable class. Earlier it was not an issue, because we had a default constructor, so Spring could create the empty bean and the binder could use the setter methods to update the fields later.

```java
@RestController
@RequestMapping("/user")
public class UserController {

    @Autowired
    ImmutableUserConfiguration immutableUserConfiguration;

    @GetMapping("/")
    public void getUserConfig() {
        System.out.println("immutable name: " + immutableUserConfiguration.getName());
        System.out.println("immutable Age: " + immutableUserConfiguration.getAge());
        System.out.println("immutable is active: " + immutableUserConfiguration.isActive());
    }
}
```

**There is no difference in the validation of the fields:**

```java
@ConfigurationProperties(prefix = "user")
@Validated
public class ImmutableUserConfiguration {

    private final String name;

    @Min(1)
    private final int age;

    private final boolean active;

    ImmutableUserConfiguration(String name, int age, boolean active) {
        this.name = name;
        this.age = age;
        this.active = active;
    }
    // getters
}
```

(Verified in Spring Boot 3: with a **single** constructor the binder uses it automatically; the older `@ConstructorBinding` annotation is only needed when the class has **more than one** constructor. A Java `record` works perfectly for this: `@ConfigurationProperties(prefix = "app.user") public record UserProps(String name, int age, boolean active) {}`.)

## 8. `@Value` vs `@ConfigurationProperties`

| | `@Value` | `@ConfigurationProperties` |
|---|---|---|
| Good for | one or two simple values | a group of related settings |
| Structure (nested, list, map) | no | **yes** |
| Validation | no | **yes** (`@Validated`) |
| Immutability | no | **yes** (constructor binding, records) |
| Relaxed binding (`first-name` = `firstName`) | limited | **yes** |
| SpEL expressions / default (`${a:b}`) | yes | no |
| IDE metadata and auto complete | no | yes (with `spring-boot-configuration-processor`) |
| Appears in `/actuator/configprops` | no | **yes** ([42 Actuator](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/42_Actuator_Notes.md)) |

**In simple words:** instead of fetching settings one by one with `@Value`, you describe them once as a small Java class. Spring fills it from the properties file, checks it (so a bad value stops the app at startup, not at 3 AM), and you inject that one class wherever you need the settings.

---

<!-- nav -->
⬅ [42 Spring Boot – Actuator](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/42_Actuator_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md)
<!-- nav -->
