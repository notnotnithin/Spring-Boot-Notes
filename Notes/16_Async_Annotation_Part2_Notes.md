# Spring Boot – @Async, Part 2: Conditions, Transactions, Return Types and Exceptions (Spring Boot #16)

<!-- nav -->
⬅ [15 Spring Boot – @Async, Part 1: Thread Pools and Executors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/15_Async_Annotation_Part1_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [17 Spring Boot – Custom Interceptors and Custom Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/17_Custom_Interceptors_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/1fRT6PzpZcW2m2ZxvkLB-dAIGAh7QFIFX/view?usp=drive_link. Examples were run on Spring Boot 3.5 and behaved as described.

## 1. Conditions for `@Async` to work properly

### 1.1 Call it from a different class

If an `@Async` method is called from **within the same class**, the proxy mechanism is skipped because **internal method calls are NOT intercepted.** (`@Async` is applied through AOP, see [11 AOP](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md).)

```java
// Wrong way: both methods in the same class, the proxy gets bypassed
@Component
public class UserService {

    public void getUserMethod() {
        System.out.println("inside getUserMethod: " + Thread.currentThread().getName());
        this.asyncMethodTest();
    }

    @Async
    public void asyncMethodTest() {
        System.out.println("inside asyncMethodTest: " + Thread.currentThread().getName());
    }
}
```

Output (not async at all):

```
inside getUserMethod: http-nio-8080-exec-1
inside asyncMethodTest: http-nio-8080-exec-1      <- same thread
```

**Correct way:** the `@Async` method should be in a **different class** (another bean) and be called through it:

```java
@RestController
public class UserController {
    @Autowired UserService userService;      // the proxy
    ...
    userService.asyncMethodTest();           // runs in task-N
}
```

### 1.2 The method must be `public`

The method annotated with `@Async` must be **public**, because AOP interception works only on public methods.

## 2. `@Async` and transaction management

**The transaction context does not transfer from the caller thread to the new thread** created by `@Async` (a transaction is bound to a thread).

![Thread boundary](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/16_Async_Annotation_Part2_Notes-01.png)

**Use case 1:** a `@Transactional` method calls an `@Async` method of another class:

```java
@Component
public class UserService {

    @Transactional
    public void updateUser() {
        // 1. update user status
        // 2. update user first name
        // 3. update user balance
        userUtility.updateUserBalance();     // @Async
    }
}

@Component
public class UserUtility {

    @Async
    public void updateUserBalance() {
        // updating user balance amount: runs in another thread,
        // so it is NOT part of updateUser()'s transaction
    }
}
```

If `updateUser()` rolls back, the balance update done by the async thread is **not rolled back.**

**Use case 2:** `@Async` and `@Transactional` on the same method:

```java
@Component
public class UserService {

    @Transactional
    @Async
    public void updateUser() {
        // 1. update user status
        // 2. update user first name
        // 3. update user balance
    }
}
```

**Use with precaution:** a new thread is created and it gets transaction management too, but the **context is not the same as the parent thread's**, so **propagation will not work as expected** (there is no parent transaction to join; `REQUIRED` starts a fresh one in the new thread).

**Use case 3:** an `@Async` method which calls a `@Transactional` method of another class:

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    UserService userService;

    @PostMapping(path = "/updateUser")
    public String updateUserMethod() {
        userService.updateUser();            // returns immediately
        return null;
    }
}

@Component
public class UserService {

    @Autowired
    UserUtility userUtility;

    @Async
    public void updateUser() {
        userUtility.updateUser();            // transaction starts here, inside the async thread
    }
}

@Component
public class UserUtility {

    @Transactional
    public void updateUser() {
        // 1. update user status
        // 2. update user first name
        // 3. update user balance
    }
}
```

The caller's thread returns immediately; the transaction lives entirely inside the async thread and ends there.

**Rule:** never assume an `@Async` method is part of the caller's transaction.

## 3. Return type of an `@Async` method

- **`void`:** fire and forget.
- **`Future<T>`** or **`CompletableFuture<T>`:** the caller gets a handle to the result. Both can be the return type of an `@Async` method. (Java multithreading notes: Callable, Future and CompletableFuture.)

### Using `Future`

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    UserService userService;

    @GetMapping(path = "/getUser")
    public String getUserMethod() {
        String output = null;
        Future<String> result = userService.performTaskAsync();
        try {
            output = result.get();                 // waits until the async task finishes
            System.out.println(output);
        } catch (Exception e) {
            System.out.println("some exception");
        }
        return output;
    }
}

@Component
public class UserService {

    @Async
    public Future<String> performTaskAsync() {
        return new AsyncResult<>("async task result");     // AsyncResult is Spring's Future implementation
    }
}
```

(`AsyncResult` is deprecated in recent Spring versions in favour of `CompletableFuture`, but still works.)

| Method of `Future` | Purpose |
|---|---|
| `boolean cancel(boolean mayInterruptIfRunning)` | attempts to cancel the task. Returns `false` if it cannot be cancelled (typically because it already completed), `true` otherwise |
| `boolean isCancelled()` | `true` if the task was cancelled before it completed |
| `boolean isDone()` | `true` if the task completed. Completion may be due to normal termination, an exception or cancellation: in all these cases it returns `true` |
| `V get()` | waits if required for the task to complete, then retrieves the result |
| `V get(long timeout, TimeUnit unit)` | waits at most the given time. Throws `TimeoutException` if the task is still not complete |

### Using `CompletableFuture` (introduced in Java 8)

```java
@Component
public class UserService {

    @Async
    public CompletableFuture<String> performTaskAsync() {
        return CompletableFuture.completedFuture("async task result");
    }
}

// caller
CompletableFuture<String> result = userService.performTaskAsync();
output = result.get();
```

`CompletableFuture` is the preferred choice: you can chain (`thenApply`, `thenCombine`) and combine results without blocking.

## 4. Exception handling in `@Async` methods

The behaviour depends on the return type.

| Method with | What happens when it throws |
|---|---|
| **a return type** (`Future` / `CompletableFuture`) | the exception is thrown on the caller's `get()` call (wrapped in `ExecutionException`), so the caller can catch and handle it |
| **no return value** (`void`) | nobody is waiting, so the exception would be lost: it needs one of the two handlers below |

### 4.1 Handle it within the `@Async` method itself

```java
@Component
public class UserService {

    @Async
    public void performTaskAsync() {
        try {
            // perform some task
        } catch (Exception e) {
            // handle the exception here
        }
    }
}
```

### 4.2 Implement a custom `AsyncUncaughtExceptionHandler`

```java
@Configuration
public class AppConfig implements AsyncConfigurer {

    @Override
    public AsyncUncaughtExceptionHandler getAsyncUncaughtExceptionHandler() {
        return new AsyncUncaughtExceptionHandler() {
            @Override
            public void handleUncaughtException(Throwable ex, Method method, Object... params) {
                System.out.println("in default Uncaught Exception method");
            }
        };
    }
}

@Component
public class UserService {

    @Async
    public void performTaskAsync() {
        int i = 0;
        System.out.println(5 / i);          // ArithmeticException
    }
}
```

Output: `in default Uncaught Exception method`.

### 4.3 If we do not handle it

Spring Boot's default **`SimpleAsyncUncaughtExceptionHandler`** is invoked. It just logs the error:

```java
public class SimpleAsyncUncaughtExceptionHandler implements AsyncUncaughtExceptionHandler {

    private static final Log logger = LogFactory.getLog(SimpleAsyncUncaughtExceptionHandler.class);

    @Override
    public void handleUncaughtException(Throwable ex, Method method, Object... params) {
        if (logger.isErrorEnabled()) {
            logger.error("Unexpected exception occurred invoking async method: " + method, ex);
        }
    }
}
```

```
task-5] .a.i.SimpleAsyncUncaughtExceptionHandler : Unexpected exception occurred invoking async method: ...
java.lang.ArithmeticException: / by zero
    at com.conceptandcoding.learningspringboot.AsyncAnnotationLearn.UserService.performTaskAsync(UserService.java:18)
```

(Verified: the log line appears on the async thread and the caller never sees the exception.)

## 5. Checklist

| Rule | Why |
|---|---|
| `@EnableAsync` somewhere | enables the proxy |
| `@Async` method in a **different bean** | self calls bypass the proxy |
| method must be `public` | AOP intercepts public methods |
| define your own executor | the default is unbounded |
| do not rely on the caller's transaction | transactions are per thread |
| return `CompletableFuture` when you need the result | otherwise exceptions are lost |
| handle exceptions of `void` methods | `AsyncUncaughtExceptionHandler` or try/catch |

**In simple words:** `@Async` works like handing a note to a colleague in another room: they do not share your transaction, you only get an answer back if you asked for a `Future`, and if they fail and nobody asked, only the log knows.

---

<!-- nav -->
⬅ [15 Spring Boot – @Async, Part 1: Thread Pools and Executors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/15_Async_Annotation_Part1_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [17 Spring Boot – Custom Interceptors and Custom Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/17_Custom_Interceptors_Notes.md) ➡
<!-- nav -->
