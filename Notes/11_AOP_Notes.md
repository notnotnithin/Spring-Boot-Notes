# Spring Boot – AOP (Aspect Oriented Programming) (Spring Boot #11)

<!-- nav -->
⬅ [10 Spring Boot – Profiles](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/10_Profile_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [12 Spring Boot – @Transactional, Part 1: Why Transactions and How @Transactional Works](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/12_Transactional_Part1_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/17HyrB63q40jFytNo-Y9RE4nnUTq7_lEy/view?usp=drive_link (typed notes), handwritten versions https://drive.google.com/file/d/1z7Owlrq2kB9m19DXHu563yBe1_XjN2CB/view?usp=drive_link and https://drive.google.com/file/d/1wDT5eUrSp7ekSD-mYcGlmWpc9zknNhw-/view?usp=drive_link. Every pointcut example in this note was run on Spring Boot 3.5 and behaved as described.

## 1. What is AOP

- In simple terms, it helps to **intercept a method invocation**, and we can perform some task **before and after** the method.
- AOP allows us to **focus on the business logic** by handling **boilerplate and repetitive code** like logging, transaction management, etc.
- An **Aspect** is the module which handles this repetitive or boilerplate code.
- It helps in achieving **reusability** and **maintainability** of the code.

Used during: **logging, transaction management, security**, and similar cross cutting concerns.

Dependency to add in `pom.xml`:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-aop</artifactId>
</dependency>
```

![Concepts](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/11_AOP_Notes-03.png)

## 2. First example

```java
@RestController
@RequestMapping(value = "/api/")
public class Employee {

    @GetMapping(path = "/fetchEmployee")
    public String fetchEmployee() {
        return "item fetched";
    }
}
```

```java
@Component
@Aspect
public class LoggingAspect {

    @Before("execution(public String com.conceptandcoding.learningspringboot.Employee.fetchEmployee())")
    public void beforeMethod() {
        System.out.println("inside beforeMethod Aspect");
    }
}
```

Call `localhost:8080/api/fetchEmployee`:

```
inside beforeMethod Aspect
item fetched
```

`@Before` intercepts the method first, then the employee is fetched.

## 3. Important AOP concepts

### 3.1 Advice

```java
@Aspect
@Component
public class LoggingAspect {

    @Before("execution(public String com.conceptandcoding.learningspringboot.Employee.fetchEmployee())")
    public void beforeMethod() {
        System.out.println("inside beforeMethod Aspect");
    }
}
```

The **`@Before` plus the method together is called the Advice**: **an action which is taken before, after or around the method execution.**

### 3.2 Pointcut

**An expression which tells where an advice should be applied.** In `execution(public String com...Employee.fetchEmployee())`:

- **Access modifier** (`public`): optional, can be omitted.
- **Return type** (`String`): required, cannot be omitted (use `*` for any).
- Then the class, the method name and the parameters.

### 3.3 Join point

The point where the **actual method invocation happens.** (A pointcut selects a set of join points.)

## 4. Types of pointcut designators

### 4.1 `execution`: matches a particular method in a particular class

```java
@Before("execution(public String com.conceptandcoding.learningspringboot.Employee.fetchEmployee())")
```

Wildcards:

- **`*`** matches **any single item**
- **`..`** matches **zero or more items**

| Expression | Matches |
|---|---|
| `execution(* com.conceptandcoding.learningspringboot.Employee.fetchEmployee())` | any return type |
| `execution(* com.conceptandcoding.learningspringboot.Employee.*(String))` | any method with a **single `String` parameter** |
| `execution(String com.conceptandcoding.learningspringboot.Employee.fetchEmployee(*))` | `fetchEmployee` taking **any single parameter** |
| `execution(String com.conceptandcoding.learningspringboot.Employee.fetchEmployee(..))` | `fetchEmployee` taking **0 or more parameters** |
| `execution(String com.conceptandcoding..fetchEmployee())` | `fetchEmployee` in the `com.conceptandcoding` package **and sub-packages** |
| `execution(String com.conceptandcoding..*())` | **any method** (no args, returns `String`) in `com.conceptandcoding` and sub-packages |

Each one is used the same way:

```java
@Before("execution(* com.conceptandcoding.learningspringboot.Employee.*(String))")
public void beforeMethod() {
    System.out.println("inside beforeMethod Aspect");
}
```

### 4.2 `within`: all methods within a class or package

```java
// runs for each method in the class Employee
@Before("within(com.conceptandcoding.learningspringboot.Employee)")

// runs for each method in this package and sub-packages
@Before("within(com.conceptandcoding.learningspringboot..*)")
```

### 4.3 `@within`: any method in a class which has this annotation

```java
@Before("@within(org.springframework.stereotype.Service)")
public void beforeMethod() {
    System.out.println("inside beforeMethod aspect");
}
```

Every method of every `@Service` class is intercepted.

### 4.4 `@annotation`: any method annotated with the given annotation

```java
@Before("@annotation(org.springframework.web.bind.annotation.GetMapping)")
public void beforeMethod() {
    System.out.println("inside beforeMethod Aspect");
}
```

This is the best way to build your **own** marker annotations (for example `@Track`, `@LogExecutionTime`) and apply an aspect only where the annotation is placed.

### 4.5 `args`: any method with particular arguments

```java
@Before("args(String, int)")
public void beforeMethod() {
    System.out.println("inside beforeMethod aspect");
}

@Component
public class EmployeeUtil {
    public void employeeHelperMethod(String str, int val) {
        System.out.println("employee helper method called");
    }
}
// called from the controller as: employeeUtil.employeeHelperMethod("xyz", 123);
```

For an object instead of a primitive type: `@Before("args(com.conceptandcoding.learningspringboot.Employee)")`.

### 4.6 `@args`: parameter class is annotated

Matches any method whose parameter's **class is annotated** with the given annotation:

```java
@Before("@args(org.springframework.stereotype.Service)")
public void beforeMethod() {
    System.out.println("inside beforeMethod aspect");
}

@Service
public class EmployeeDAO { }

public class EmployeeUtil {
    public void employeeHelperMethod(EmployeeDAO employeeDAO) {     // EmployeeDAO is @Service
        System.out.println("employee helper method called");
    }
}
```

### 4.7 `target`: any method on a particular instance of a class

```java
@Before("target(com.conceptandcoding.learningspringboot.EmployeeUtil)")
public void beforeMethod() {
    System.out.println("inside beforeMethod aspect");
}
```

`target` also works with an **interface**: every implementation is matched.

```java
public interface IEmployee {
    void fetchEmployeeMethod();
}

@Component
@Qualifier("tempEmployee")
public class TempEmployee implements IEmployee {
    @Override
    public void fetchEmployeeMethod() {
        System.out.println("in temp Employee fetch method");
    }
}

@Component
@Qualifier("permaEmployee")
public class PermanentEmployee implements IEmployee {
    @Override
    public void fetchEmployeeMethod() {
        System.out.println("inside permanent fetch employee method");
    }
}

@Before("target(com.conceptandcoding.learningspringboot.IEmployee)")
public void beforeMethod() {
    System.out.println("inside beforeMethod aspect");
}
```

Calling through `@Qualifier("tempEmployee") IEmployee employeeObj` prints `inside beforeMethod aspect` then `in temp Employee fetch method`.

### 4.8 Combining pointcuts

Use `&&` (and), `||` (or):

```java
@Before("execution(* com.conceptandcoding.learningspringboot.EmployeeController.*()) "
      + "&& within(com.conceptandcoding.learningspringboot.EmployeeController)")
public void beforeAndMethod() {
    System.out.println("inside beforeAndMethod aspect");
}
```

### 4.9 Named pointcuts

Give a pointcut a name once and reuse it:

```java
@Aspect
@Component
public class LoggingAspect {

    @Pointcut("execution(* com.conceptandcoding.learningspringboot.EmployeeController.*())")
    public void employeeControllerMethods() { }

    @Before("employeeControllerMethods()")
    public void beforeMethod() {
        System.out.println("inside beforeMethod aspect");
    }
}
```

## 5. Types of advice

| Advice | When it runs |
|---|---|
| `@Before` | before the method |
| `@After` | after the method (finally) |
| `@AfterReturning` | after a normal return (can see the result) |
| `@AfterThrowing` | after an exception |
| `@Around` | **surrounds** the method: before and after, and it decides whether to run the method at all |

`@Before` and `@After` are simple and we have already seen them. **`@Around`** takes a `ProceedingJoinPoint`:

```java
@Aspect
@Component
public class LoggingAspect {

    @Around("execution(* com.conceptandcoding.learningspringboot.EmployeeUtil.*(..))")
    public Object aroundMethod(ProceedingJoinPoint joinPoint) throws Throwable {
        System.out.println("inside before Method aspect");
        Object result = joinPoint.proceed();            // the real method runs here
        System.out.println("inside after Method aspect");
        return result;
    }
}
```

Output for the call to `employeeHelperMethod`:

```
inside before Method aspect
employee helper method called
inside after Method aspect
```

> Always **call `proceed()`** and **return its result** (verified: the original video snippet returned `void`, which only works for `void` target methods). Without `proceed()` the real method is never executed. `@Around` is the one to use for timing a method, retries, caching or transactions.

## 6. How AOP works internally

Two questions: **how does the interception work?** and **what if we have thousands of pointcuts, is every method call matched against all of them?**

### 6.1 At application startup

![Startup](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/11_AOP_Notes-01.png)

1. Look for `@Aspect` annotated classes.
2. **Parse the pointcut expressions** (done by the `PointcutParser` class) and **store them in an efficient data structure or cache** after parsing, so matching is cheap later.
3. Look for `@Component`, `@Service`, `@Controller`, etc. classes (all the beans).
4. For each class, check whether it is **eligible for interception** based on the pointcut expressions (done by `AbstractAutoProxyCreator`).
5. If yes, create a **proxy** using a **JDK dynamic proxy** (when the bean implements an interface) or a **CGLIB proxy** (Code Generation Library, a generated subclass). In Spring Boot, CGLIB is the default (verified: the bean's class was a CGLIB subclass). This proxy class has code that **runs the advice before the method, then the method, and then the advice after.**

So the matching is done **once at startup**, not on every call. Beans that match nothing are left untouched, with zero overhead.

### 6.2 When a request comes in

![Runtime](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/11_AOP_Notes-02.png)

The bean that gets injected is actually the **proxy.** When the caller invokes the method, the proxy runs the advice, calls the real object, and runs the after advice.

### 6.3 Limitations that follow from the proxy design

- **Self invocation is not intercepted:** if a method calls another method **of the same class** (`this.other()`), the call does not go through the proxy, so advice on `other()` does not run. Put it in another bean.
- Only **Spring beans** and **public methods** (for proxy based AOP) are intercepted.
- `final` classes or methods cannot be proxied by CGLIB.

**In simple words:** AOP puts a thin wrapper around your beans. Instead of copying "log this" or "start a transaction" into 50 methods, you write it once in an aspect, describe where it applies with a pointcut, and Spring wraps the matching beans in a proxy that runs your code before, after or around them.

---

<!-- nav -->
⬅ [10 Spring Boot – Profiles](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/10_Profile_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [12 Spring Boot – @Transactional, Part 1: Why Transactions and How @Transactional Works](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/12_Transactional_Part1_Notes.md) ➡
<!-- nav -->
