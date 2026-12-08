# Spring Boot – Custom Interceptors and Custom Annotations (Spring Boot #17)

<!-- nav -->
⬅ [16 Spring Boot – @Async, Part 2: Conditions, Transactions, Return Types and Exceptions](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/16_Async_Annotation_Part2_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [18 Spring Boot – Filters vs Interceptors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/18_Filters_vs_Interceptors_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/1vrrz89rlN3Zdkndwi2WyWQ2rwkax0yFi/view?usp=drive_link. Prerequisites: [11 AOP](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md) and Java annotations. Every example here was run on Spring Boot 3.5 and produced the output shown.

## 1. What is an interceptor

An **interceptor is a mediator which gets invoked before or after your actual code.**

You will need to write your own in later topics like Spring Boot caching, logging, authentication, and so on.

There are **two kinds** in this note:

1. An interceptor for requests **before they even reach a specific controller class** (`HandlerInterceptor`, Spring MVC).
2. An interceptor for requests **after they have reached the controller**, around the methods we choose (a custom annotation plus AOP `@Around`).

## 2. Interceptor before the request reaches the controller: `HandlerInterceptor`

![Interceptor flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/17_Custom_Interceptors_Notes-01.png)

The `DispatcherServlet` (see [01 Introduction](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/01_Introduction_Notes.md)) finds the controller and, before calling it, runs the interceptors.

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    User user;

    @GetMapping(path = "/getUser")
    public String getUser() {
        user.getUser();
        return "success";
    }
}
```

**Step 1: implement `HandlerInterceptor`** (a Spring bean):

```java
@Component
public class MyCustomInterceptor implements HandlerInterceptor {

    @Override
    public boolean preHandle(HttpServletRequest request,
                             HttpServletResponse response, Object handler) throws Exception {
        System.out.println("inside pre handle Method");
        return true;
    }

    @Override
    public void postHandle(HttpServletRequest request,
                           HttpServletResponse response, Object handler,
                           @Nullable ModelAndView modelAndView) throws Exception {
        System.out.println("inside post handle method");
    }

    @Override
    public void afterCompletion(HttpServletRequest request,
                                HttpServletResponse response, Object handler,
                                @Nullable Exception ex) throws Exception {
        System.out.println("inside after completion method");
    }
}
```

| Method | When it runs |
|---|---|
| `preHandle` | **before** the controller method. Return `true` to continue, `false` to stop the request here |
| `postHandle` | **after** the controller method returned successfully, before the response is rendered. Not called if the controller threw an exception |
| `afterCompletion` | **after the whole request is complete**, **always** (even on exception: `ex` is then non null). Good for cleanup |

**Step 2: register it** through `WebMvcConfigurer`:

```java
@Configuration
public class AppConfig implements WebMvcConfigurer {

    @Autowired
    MyCustomInterceptor myCustomInterceptor;

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(myCustomInterceptor)
                .addPathPatterns("/api/*")                                   // apply to these URL patterns
                .excludePathPatterns("/api/updateUser", "/api/deleteUser");  // exclude these URL patterns
    }
}
```

Calling `http://localhost:8080/api/getUser`:

```
inside pre handle Method
hitting db to get the userdata          <- the controller / service work
inside post handle method
inside after completion method
```

`/api/*` matches one path segment (use `/api/**` for deeper paths). A request to `/api/skip` that is excluded never touches the interceptor (verified).

## 3. Interceptor around chosen methods: custom annotation + AOP

### Step 1: create a custom annotation

A custom annotation is created with the **`@interface`** keyword:

```java
public @interface MyCustomAnnotation {
}

public class User {

    @MyCustomAnnotation
    public void updateUser() {
        // some business logic
    }
}
```

Two important **meta annotations** control it:

**`@Target`:** where the annotation can be applied (method, class, constructor, ...).

```java
@Target(ElementType.METHOD)
public @interface MyCustomAnnotation { }

@Target({ElementType.CONSTRUCTOR, ElementType.METHOD, ElementType.PARAMETER, ElementType.FIELD})
public @interface MyCustomAnnotation { }
```

**`@Retention`:** how long the annotation is kept.

| Policy | Meaning |
|---|---|
| `RetentionPolicy.SOURCE` | discarded by the compiler itself, **not even recorded in the `.class` file** |
| `RetentionPolicy.CLASS` | recorded in the `.class` file but **ignored by the JVM at run time** (the default) |
| `RetentionPolicy.RUNTIME` | recorded in the `.class` file **and available at run time** (through reflection) |

```java
@Target({ElementType.METHOD})
@Retention(RetentionPolicy.SOURCE)
public @interface MyCustomAnnotation { }
// after compilation, User.class has NO trace of @MyCustomAnnotation on updateUser()
```

```java
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface MyCustomAnnotation { }
// after compilation, User.class keeps the annotation and it can be read at run time
```

An interceptor can only see our annotation if it is **`RUNTIME`.**

### Annotation attributes (methods that act like fields)

Rules: **no parameters, no body**; the return type is restricted to **primitive types, `String`, `Enum`, `Class<?>`, other annotations, or arrays of those.**

```java
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface MyCustomAnnotation {
    String key() default "defaultKeyName";
}

public class User {

    @MyCustomAnnotation(key = "userKey")
    public void updateUser() {
        // some business logic
    }
}
```

Multiple attribute types:

```java
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface MyCustomAnnotation {

    int intKey() default 0;
    String stringKey() default "defaultString";
    Class<?> classTypeKey() default String.class;
    MyCustomEnum enumKey() default MyCustomEnum.ENUM_VAL1;
    String[] stringArrayKey() default {"default1", "default2"};
    int[] intArrayKey() default {1, 2};
}

public class User {

    @MyCustomAnnotation(
        intKey = 10,
        stringKey = "user",
        classTypeKey = User.class,
        enumKey = MyCustomEnum.ENUM_VAL2
    )
    public void updateUser() {
        // some business logic
    }
}
```

### Step 2: create the custom interceptor with AOP

```java
@Target({ElementType.METHOD})
@Retention(RetentionPolicy.RUNTIME)
public @interface MyCustomAnnotation {
    String name() default "";
}

@Component
public class User {

    @MyCustomAnnotation(name = "user")
    public void getUser() {
        System.out.println("get the user details");
    }
}

@Component
@Aspect
public class MyCustomInterceptor {

    @Around("@annotation(com.conceptandcoding.learningspringboot.CustomInterceptor.MyCustomAnnotation)") // pointcut expression
    public Object invoke(ProceedingJoinPoint joinPoint) throws Throwable {                               // advice

        System.out.println("do something before actual method");

        Method method = ((MethodSignature) joinPoint.getSignature()).getMethod();

        if (method.isAnnotationPresent(MyCustomAnnotation.class)) {
            MyCustomAnnotation annotation = method.getAnnotation(MyCustomAnnotation.class);
            System.out.println("name from annotation: " + annotation.name());
        }

        Object result = joinPoint.proceed();            // the real method

        System.out.println("do something after actual method");
        return result;
    }
}
```

(Verified output. The video's `invoke` returned `void`; returning the `proceed()` result, as above, keeps it working for methods that return a value.)

```
do something before actual method
name from annotation: user
get the user details
do something after actual method
```

The pointcut (`@annotation(...)`) selects every method carrying `@MyCustomAnnotation`; inside the advice we read the annotation's attributes through reflection. This is how annotations like `@Transactional`, `@Cacheable` and `@Async` work (with their own advice).

## 4. `HandlerInterceptor` vs the annotation approach

| | `HandlerInterceptor` | custom annotation + `@Around` |
|---|---|---|
| Level | HTTP request, before the controller | any Spring bean method |
| Sees | `HttpServletRequest` / `Response` | method, arguments, annotation attributes |
| Selected by | URL patterns | the annotation placed on a method |
| Typical use | auth checks, request logging, headers | timing, caching, audit, custom permissions |

**In simple words:** an interceptor is a checkpoint. One checkpoint stands at the road entrance (`HandlerInterceptor`: every request on these URLs), another stands in front of any door you stick a special label on (`@MyCustomAnnotation`).

---

<!-- nav -->
⬅ [16 Spring Boot – @Async, Part 2: Conditions, Transactions, Return Types and Exceptions](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/16_Async_Annotation_Part2_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [18 Spring Boot – Filters vs Interceptors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/18_Filters_vs_Interceptors_Notes.md) ➡
<!-- nav -->
