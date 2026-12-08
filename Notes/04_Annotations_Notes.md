# Spring Boot – Web Annotations (Spring Boot #4)

<!-- nav -->
⬅ [03 Spring Boot – Maven and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/03_Maven_and_its_Lifecycle_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [05 Spring Boot – Bean and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/05_Bean_and_its_Lifecycle_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1YrkztBBsuf7vq--0npU_KG931RlCEjLx/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/1xWhI8B3t9vX1ya5nPelg4jnIXd8VeosO/view?usp=drive_link.

![Annotations overview](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/04_Annotations_Notes-01.png)

## 1. `@Controller`

It indicates that the class is responsible for **handling incoming HTTP requests.** It is itself a `@Component`, so Spring creates a bean of it.

```java
@Target({ElementType.TYPE})
@Retention(RetentionPolicy.RUNTIME)
@Documented
@Component
public @interface Controller {
    @AliasFor(annotation = Component.class)
    String value() default "";
}
```

## 2. `@RestController`

```
@RestController = @Controller + @ResponseBody
```

## 3. `@ResponseBody`

- Denotes that the **return value of the controller method should be serialized to the HTTP response body.** In other words, it tells Spring "this is not a view name, it is the actual HTTP response body, send it as it is."
- If we **do not** provide `@ResponseBody` (with plain `@Controller`), Spring considers the returned value as the **name of a view** and tries to resolve and render it.

## 4. `@RequestMapping`

**Maps a web request to its handler class or handler method.**

- At **class level** it provides the **common path** on top.
- At **method level** it provides the **specific path** for a specific request.

Attributes:

1. `value`, `path` (both are the same, aliases)
2. `method` (GET, POST, ...)
3. `consumes`, `produces` (content types accepted / returned)
4. It is itself meta-annotated with `@Mapping`
5. `@Reflective(ControllerMappingReflectiveProcessor.class)` (for native image support)

```java
@RequestMapping(path = "/fetchUser",
                method = RequestMethod.GET,
                consumes = "application/json",
                produces = "application/json")
```

The annotation definition has these members: `name`, `value` / `path`, `method`, `params`, `headers`, `consumes`, `produces`.

Shortcuts: `@GetMapping`, `@PostMapping`, `@PutMapping`, `@DeleteMapping`, `@PatchMapping` are `@RequestMapping` with the method already set.

## 5. `@RequestParam`

Used to **bind a request parameter to a controller method parameter.**

```
http://localhost:8080/api/fetchUser?firstName=SHRAYANSH&lastName=JAIN&age=32
                       \_________/ path        \______ request parameters ______/
```

```java
@RestController
@RequestMapping(value = "/api/")
public class SampleController {

    @GetMapping(path = "/fetchUser")
    public String getUserDetails(@RequestParam(name = "firstName") String firstName,
                                 @RequestParam(name = "lastName", required = false) String lastName,
                                 @RequestParam(name = "age") int age) {
        return "fetching and returning user details based on first name = " + firstName
                + " , lastName = " + lastName + " and age is = " + age;
    }
}
```

- **By default `required = true`.** If the value is not present, the method is not invoked (Spring returns `400 Bad Request`).
- If `required = false` and the value is missing, it is considered `null`. (So use a wrapper type like `Integer` for an optional number; a primitive `int` cannot hold `null`. You can also give `defaultValue = "..."`.)

### Type conversion

The framework **automatically converts** the request parameter's string value to the type you declared:

1. Primitive types: `int`, `long`, `float`, `double`, `boolean`, ...
2. Wrapper classes: `Integer`, `Long`, `Float`, `Double`, `Boolean`, ...
3. `String`: request parameters are inherently strings only.
4. Enums: you can bind request parameters to enum types.
5. **Custom object types:** possible using a registered **`PropertyEditor`.**

### Custom conversion with `PropertyEditor`

```java
@RestController
@RequestMapping(value = "/api/")
public class SampleController {

    @InitBinder
    protected void initBinder(WebDataBinder binder) {
        binder.registerCustomEditor(String.class, "firstName", new FirstNamePropertyEditor());
    }

    @GetMapping(path = "/fetchUser")
    public String getUserDetails(@RequestParam(name = "firstName") String firstName,
                                 @RequestParam(name = "lastName", required = false) String lastName,
                                 @RequestParam(name = "age") int age) {
        return "fetching and returning user details based on first name = " + firstName
                + " , lastName = " + lastName + " and age is = " + age;
    }
}

public class FirstNamePropertyEditor extends PropertyEditorSupport {
    @Override
    public void setAsText(String text) throws IllegalArgumentException {
        setValue(text.trim().toLowerCase());
    }
}
```

With `?firstName=SHRAYANSH`, the method receives `shrayansh` (trimmed and lower-cased). (`@InitBinder` takes a `WebDataBinder`; the type used in the source's snippet is the same binder.)

## 6. `@PathVariable`

Used to **extract values from the path of the URL** and bind them to a controller method parameter.

```java
@RestController
@RequestMapping(value = "/api/")
public class SampleController {

    @GetMapping(path = "/fetchUser/{firstName}")
    public String getUserDetails(@PathVariable(value = "firstName") String firstName) {
        return "fetching and returning user details based on first name = " + firstName;
    }
}
```

`GET /api/fetchUser/SHRAYANSH` gives `firstName = SHRAYANSH`.

| | `@PathVariable` | `@RequestParam` |
|---|---|---|
| Where | inside the path `/fetchUser/{id}` | after `?` : `?id=5` |
| Typical use | identify a resource | filter, sort, paginate, optional inputs |

## 7. `@RequestBody`

Binds the **body of the HTTP request (typically JSON) to a controller method parameter (a Java object).**

```java
@RestController
@RequestMapping(value = "/api/")
public class SampleController {

    @PostMapping(path = "/saveUser")
    public String getUserDetails(@RequestBody User user) {
        return "User created" + user.username + ":" + user.email;
    }
}

public class User {

    @JsonProperty("user_name")
    String username;
    String email;

    public String getUsername() { return username; }
    public void setUsername(String username) { this.username = username; }
    public String getEmail() { return email; }
    public void setEmail(String email) { this.email = email; }
}
```

```bash
curl --location --request POST 'http://localhost:8080/api/saveUser' \
  --header 'Content-Type: application/json' \
  --data-raw '{
      "user_name": "Shrayansh",
      "email": "sjaytest@gmail.com"
  }'
```

`@JsonProperty("user_name")` maps the JSON key `user_name` to the Java field `username`. Jackson (added by the web starter) does the JSON to object conversion.

## 8. `ResponseEntity`

Represents the **entire HTTP response:** header, status, response body, etc. Use it when you want control over the status code and headers.

```java
@RestController
@RequestMapping(value = "/api/")
public class SampleController {

    @GetMapping(path = "/fetchUser")
    public ResponseEntity<String> getUserDetails(@RequestParam(value = "firstName") String firstName) {
        String output = "fetched User details of " + firstName;
        return ResponseEntity.status(HttpStatus.OK).body(output);
    }
}
```

(More on this in [20 Response Entity and Response Codes](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/20_Response_Entity_and_Response_Codes_Notes.md).)

## 9. Summary

| Annotation | Purpose |
|---|---|
| `@Controller` | class handles HTTP requests (returns view names by default) |
| `@RestController` | `@Controller` + `@ResponseBody` (returns data) |
| `@ResponseBody` | return value goes into the HTTP response body |
| `@RequestMapping` | map a request (path, method, consumes, produces) to a class or method |
| `@RequestParam` | bind a query parameter |
| `@PathVariable` | bind a value from the URL path |
| `@RequestBody` | bind the JSON body to an object |
| `ResponseEntity` | full control of status, headers and body |

**In simple words:** these annotations tell Spring where each piece of the incoming request goes: the path decides which method, the `?` part and the `{}` part become simple parameters, the JSON body becomes an object, and `ResponseEntity` lets you say exactly what to send back.

---

<!-- nav -->
⬅ [03 Spring Boot – Maven and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/03_Maven_and_its_Lifecycle_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [05 Spring Boot – Bean and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/05_Bean_and_its_Lifecycle_Notes.md) ➡
<!-- nav -->
