# Spring Boot – Filters vs Interceptors (Spring Boot #18)

<!-- nav -->
⬅ [17 Spring Boot – Custom Interceptors and Custom Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/17_Custom_Interceptors_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [19 Spring Boot – HATEOAS RESTful API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/19_HATEOAS_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/1mFhfPQ5NH7kl4hghdw02B-cGe4Eyzosa/view?usp=drive_link. The ordering outputs below were verified by running the code on Spring Boot 3.5.

## 1. The difference in one line each

- **Filter:** intercepts the HTTP request and response **before they reach the servlet.** It is a **Servlet (Jakarta EE) feature.**
- **Interceptor:** is **specific to the Spring framework** and intercepts the HTTP request and response **before they reach the controller.**

![Where they sit](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/18_Filters_vs_Interceptors_Notes-01.png)

### What is a servlet

A servlet is a Java class which **accepts the incoming request, processes it and returns the response.** We can create **multiple servlets:**

- Servlet 1 can be configured to handle REST APIs
- Servlet 2 can be configured to handle SOAP APIs, etc.

Similarly, **`DispatcherServlet`** is the servlet provided by Spring, and by default it is configured to handle all APIs (`/*`).

### Filter

Used when we want to intercept the HTTP request and response and add logic **agnostic of the underlying servlets** (it applies before any servlet, whatever it is). We can have **many filters with ordering** between them.

### Interceptor

Used when we want to intercept the HTTP request and response and add logic **specific to a particular servlet** (the Spring `DispatcherServlet`). We can have **many interceptors with ordering** between them too.

**In simple words:** the filter is the security gate of the whole building (everyone entering any office passes it). The interceptor is the reception desk of one particular office (Spring MVC), and only sees visitors going there.

## 2. Multiple interceptors and their ordering

`preHandle`, `postHandle` and `afterCompletion` were shown in [17 Custom Interceptors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/17_Custom_Interceptors_Notes.md). Here is how to add more than one. **If `preHandle` returns `false`, the next interceptors and the controller will not be invoked at all.**

```java
@Configuration
public class AppConfig implements WebMvcConfigurer {

    @Autowired
    MyCustomInterceptor1 myCustomInterceptor1;

    @Autowired
    MyCustomInterceptor2 myCustomInterceptor2;

    @Override
    public void addInterceptors(InterceptorRegistry registry) {

        // the order below is maintained while calling interceptors
        registry.addInterceptor(myCustomInterceptor1)
                .addPathPatterns("/api/*")                                    // apply to these URL patterns
                .excludePathPatterns("/api/updateUser", "/api/deleteUser");   // exclude these URL patterns

        registry.addInterceptor(myCustomInterceptor2)
                .addPathPatterns("/api/*")
                .excludePathPatterns("/api/updateUser");
    }
}
```

Output (the order is a stack: first in, last out for the "after" callbacks):

```
inside pre handle Method - MyCustomInterceptor1
inside pre handle Method - MyCustomInterceptor2
hitting db to get the userdata            <- controller
inside post handle method - MyCustomInterceptor2
inside post handle method - MyCustomInterceptor1
inside after completion method - MyCustomInterceptor2
inside after completion method - MyCustomInterceptor1
```

(Order controls: the registration order. You can also call `.order(n)` on the registration.)

**If an interceptor's `preHandle` returns `false`** (verified): the later interceptors and the controller are skipped, no `postHandle` runs, and `afterCompletion` runs **only for the interceptors whose `preHandle` already returned `true`.** The interceptor that returned `false` is responsible for writing the response (otherwise the client gets an empty `200`).

## 3. How to add filters

A filter implements the `jakarta.servlet.Filter` interface (Spring Boot 3 uses `jakarta.servlet`; Boot 2 used `javax.servlet`):

```java
import jakarta.servlet.*;
import java.io.IOException;

public class MyFilter1 implements Filter {

    @Override
    public void init(FilterConfig filterConfig) throws ServletException {
        Filter.super.init(filterConfig);
    }

    @Override
    public void doFilter(ServletRequest servletRequest,
                         ServletResponse servletResponse,
                         FilterChain filterChain) throws IOException, ServletException {

        System.out.println("MyFilter1 inside");
        filterChain.doFilter(servletRequest, servletResponse);     // go to the next filter / servlet
        System.out.println("MyFilter1 completed");
    }

    @Override
    public void destroy() {
        Filter.super.destroy();
    }
}
```

`MyFilter2` is the same with `MyFilter2` in the messages. Register them with **`FilterRegistrationBean`**, which sets the URL patterns and the **order** (lower number first):

```java
@Configuration
public class AppConfig {

    @Bean
    public FilterRegistrationBean<MyFilter1> myFirstFilter() {
        FilterRegistrationBean<MyFilter1> filterRegistrationBean = new FilterRegistrationBean<>();
        filterRegistrationBean.setFilter(new MyFilter1());
        filterRegistrationBean.addUrlPatterns("/*");
        filterRegistrationBean.setOrder(2);
        return filterRegistrationBean;
    }

    @Bean
    public FilterRegistrationBean<MyFilter2> mySecondFilter() {
        FilterRegistrationBean<MyFilter2> filterRegistrationBean = new FilterRegistrationBean<>();
        filterRegistrationBean.setFilter(new MyFilter2());
        filterRegistrationBean.addUrlPatterns("/*");
        filterRegistrationBean.setOrder(1);
        return filterRegistrationBean;
    }
}
```

Output (`MyFilter2` has the lower order number so it runs first):

```
MyFilter2 inside
MyFilter1 inside
hitting db to get the userdata
MyFilter1 completed
MyFilter2 completed
```

The code after `filterChain.doFilter(...)` runs on the way back, so filters unwind in reverse order. If a filter does **not** call `doFilter`, the request stops there.

## 4. Filters and interceptors together

```
MyFilter2 inside
MyFilter1 inside
inside pre handle Method - MyCustomInterceptor1
inside pre handle Method - MyCustomInterceptor2
hitting db to get the userdata                 <- controller
inside post handle method - MyCustomInterceptor2
inside post handle method - MyCustomInterceptor1
inside after completion method - MyCustomInterceptor2
inside after completion method - MyCustomInterceptor1
MyFilter1 completed
MyFilter2 completed
```

(Verified in the same order.) **The filters wrap everything:** they run first, then Spring MVC's interceptors, then the controller; on the way back it is the reverse.

## 5. Comparison

| | Filter | Interceptor |
|---|---|---|
| Belongs to | Servlet specification (Jakarta EE) | Spring MVC |
| Runs | before the `DispatcherServlet` (any servlet) | after `DispatcherServlet` picked the handler, before the controller |
| Knows the controller / handler method | no | **yes** (`handler` parameter) |
| Can access request/response body easily | yes (can wrap them) | limited (stream already consumed or hard to wrap) |
| Spring beans and DI | possible if registered as a bean | easy, it is a bean |
| Typical use | security (like Spring Security's filter chain), CORS, compression, request logging, wrapping the request | auth checks per handler, audit logging, adding model attributes, measuring controller time |
| Ordering | `FilterRegistrationBean.setOrder`, or `@Order` | registration order or `.order(n)` |
| Callbacks | `init`, `doFilter`, `destroy` | `preHandle`, `postHandle`, `afterCompletion` |

**Rule of thumb:** need it for **every** request, or need to change the raw request/response (security, CORS, encoding)? **Filter.** Need to know **which controller method** will handle it, or only care about Spring MVC requests? **Interceptor.**

---

<!-- nav -->
⬅ [17 Spring Boot – Custom Interceptors and Custom Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/17_Custom_Interceptors_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [19 Spring Boot – HATEOAS RESTful API](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/19_HATEOAS_Notes.md) ➡
<!-- nav -->
