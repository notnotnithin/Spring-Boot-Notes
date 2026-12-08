# Spring Boot – @Async, Part 1: Thread Pools and Executors (Spring Boot #15)

<!-- nav -->
⬅ [14 Spring Boot – @Transactional, Part 3: Isolation Levels and Locking](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/14_Transactional_Part3_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [16 Spring Boot – @Async, Part 2: Conditions, Transactions, Return Types and Exceptions](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/16_Async_Annotation_Part2_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/1gw3frdhMRJY47k9kji7sMellmtu4hfSQ/view?usp=drive_link. Every use case below was run on Spring Boot 3.5 and the behaviour matched.

## 1. What is a thread pool

- A **collection of threads (workers)** which are available to perform the submitted tasks.
- Once a task is completed, the worker thread **goes back to the pool** and waits for a new task to be assigned.
- So **threads can be reused** (no creation cost for each task).

```
Application submits tasks  ->  [Task1][Task2][Task3] ... [Task n]   (queue)
                                    |
                      Thread Pool: Thread1, Thread2 ...
```

In Java a thread pool is created with a `ThreadPoolExecutor` object:

```java
int minPoolSize = 2;
int maxPoolSize = 4;
int queueSize = 3;

ThreadPoolExecutor poolTaskExecutor = new ThreadPoolExecutor(
        minPoolSize, maxPoolSize,
        1, TimeUnit.HOURS,                       // keepAliveTime for threads above the core size
        new ArrayBlockingQueue<>(queueSize));
```

![How the pool grows](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/15_Async_Annotation_Part1_Notes-02.png)

How `ThreadPoolExecutor` reacts to a new task: **fill the core threads first, then fill the queue, only then create extra threads up to the max, and after that reject.** (More on this in the Java multithreading notes, thread pools.)

## 2. `@Async`

- Used to **mark a method that should run asynchronously.**
- It runs in **a different thread, without blocking the calling (main) thread.**

```java
@SpringBootApplication
@EnableAsync
public class SpringbootApplication {
    public static void main(String[] args) {
        SpringApplication.run(SpringbootApplication.class, args);
    }
}

@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    UserService userService;

    @GetMapping(path = "/getUser")
    public String getUserMethod() {
        System.out.println("inside getUserMethod: " + Thread.currentThread().getName());
        userService.asyncMethodTest();
        return "";
    }
}

@Component
public class UserService {

    @Async
    public void asyncMethodTest() {
        System.out.println("inside asyncMethodTest: " + Thread.currentThread().getName());
    }
}
```

`@EnableAsync` switches the feature on (it registers the proxy that intercepts `@Async` methods).

Output (hitting the API repeatedly):

```
inside getUserMethod: http-nio-8080-exec-1
inside asyncMethodTest: task-1
inside getUserMethod: http-nio-8080-exec-2
inside asyncMethodTest: task-2
...
inside getUserMethod: http-nio-8080-exec-8
inside asyncMethodTest: task-8
```

The controller runs in a Tomcat thread (`http-nio-8080-exec-N`), the async method runs in another thread (`task-N`).

## 3. Which executor does `@Async` use?

Many places say: *Spring Boot uses `SimpleAsyncTaskExecutor` by default, which creates a new thread every time.* That is **not fully correct.**

The framework code (`AsyncExecutionInterceptor.getDefaultExecutor`) first **looks for a default executor**, and **only if none is found** does it use `SimpleAsyncTaskExecutor`:

```java
@Nullable
protected Executor getDefaultExecutor(@Nullable BeanFactory beanFactory) {
    Executor defaultExecutor = super.getDefaultExecutor(beanFactory);
    return (defaultExecutor != null ? defaultExecutor : new SimpleAsyncTaskExecutor());
}
```

![Executor choice](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/15_Async_Annotation_Part1_Notes-01.png)

### Use case 1: no executor defined by us

```java
@SpringBootApplication
public class SpringbootApplication { ... }

@Configuration
@EnableAsync
public class AppConfig { }

@Component
public class UserService {
    @Async
    public void asyncMethodTest() {
        System.out.println("inside asyncMethodTest: " + Thread.currentThread().getName());
    }
}
```

During startup Spring Boot sees that **no `ThreadPoolTaskExecutor` bean is present**, so it creates its own default `ThreadPoolTaskExecutor` (bean name `applicationTaskExecutor`, thread name prefix `task-`) with:

| Property | Value |
|---|---|
| `corePoolSize` | 8 |
| `maxPoolSize` | 2147483647 (`Integer.MAX_VALUE`) |
| `keepAliveSeconds` | 60 |
| `queueCapacity` | 2147483647 (`Integer.MAX_VALUE`) |

**`ThreadPoolTaskExecutor`** is nothing but a Spring object which is a **wrapper around Java's `ThreadPoolExecutor`** (its `initializeExecutor` does `new ThreadPoolExecutor(corePoolSize, maxPoolSize, keepAliveSeconds, SECONDS, queue, threadFactory, rejectedExecutionHandler)`, with hooks `execute`, `beforeExecute`, `afterExecute`).

**This default is not recommended at all. Why?**

1. **Under-utilisation of threads:** with a fixed small core size and an **unbounded queue** (size is huge), most tasks sit in the queue instead of creating new threads (extra threads are created only when the queue is full, which never happens).
2. **High latency:** because the queue is so big, tasks queue up and wait a long time under load.
3. **Thread exhaustion:** if the queue ever does fill up, the executor creates threads up to `Integer.MAX_VALUE`, and the server may go down from the overhead of managing so many threads.
4. **High memory usage:** each thread needs memory; that many threads can degrade performance.

### Use case 2: our own `ThreadPoolTaskExecutor` (recommended)

```java
@SpringBootApplication
@EnableAsync
public class SpringbootApplication {

    @Bean
    public Executor taskPoolExecutor() {
        int corePoolSize = 2;
        int maxPoolSize = 4;
        int queueSize = 3;

        ThreadPoolTaskExecutor poolTaskExecutor = new ThreadPoolTaskExecutor();
        poolTaskExecutor.setCorePoolSize(corePoolSize);
        poolTaskExecutor.setMaxPoolSize(maxPoolSize);
        poolTaskExecutor.setQueueCapacity(queueSize);
        poolTaskExecutor.setThreadNamePrefix("MyThread-");
        poolTaskExecutor.initialize();
        return poolTaskExecutor;
    }

    public static void main(String[] args) {
        SpringApplication.run(SpringbootApplication.class, args);
    }
}

@Component
public class UserService {
    @Async
    public void asyncMethodTest() { ... }
}
```

During startup Spring Boot sees that a `ThreadPoolTaskExecutor` bean is present, **so it makes it the default.** Even when we use `@Async` without any name, our pool gets picked (threads are named `MyThread-1`, `MyThread-2`, ...).

Behaviour under load (put a `sleep` in the async method to simulate load), with core 2, max 4, queue 3:

```
requests 1, 2     -> MyThread-1, MyThread-2        (core threads used)
requests 3, 4, 5  -> wait in the queue             (queue got full)
requests 6, 7     -> MyThread-3, MyThread-4        (new threads created up to the max pool size)
request 8         -> java.util.concurrent.RejectedExecutionException   (any new request is rejected)
```

This is **recommended**, as it solves all the issues of use case 1: you choose the pool size, the queue size and what happens when the pool is saturated.

### Use case 3: our own Java `ThreadPoolExecutor` bean

```java
@Bean
public Executor taskPoolExecutor() {
    int minPoolSize = 2, maxPoolSize = 4, queueSize = 3;
    return new ThreadPoolExecutor(minPoolSize, maxPoolSize, 1, TimeUnit.HOURS,
            new ArrayBlockingQueue<>(queueSize), new CustomThreadFactory());
}

class CustomThreadFactory implements ThreadFactory {
    private final AtomicInteger threadNo = new AtomicInteger(1);

    @Override
    public Thread newThread(Runnable r) {
        return new Thread(r, "MyThread-" + threadNo.getAndIncrement());
    }
}
```

At startup Spring Boot sees a Java `ThreadPoolExecutor` bean (not Spring's wrapper) so it does **not** create its own default `ThreadPoolTaskExecutor`, and it does not pick this one as the default either. The default becomes **`SimpleAsyncTaskExecutor`:**

```
inside asyncMethodTest: SimpleAsyncTaskExecutor-1
inside asyncMethodTest: SimpleAsyncTaskExecutor-2
...
```

(Verified. Reason: `@Async` looks for a single `TaskExecutor` bean, or an `Executor` bean named `taskExecutor`. A plain `Executor` bean with another name is neither, and it also makes Boot back off from creating its own. Name your bean **`taskExecutor`** and it is picked as the default.)

**`SimpleAsyncTaskExecutor` is not recommended at all. It creates a new thread every time:**

1. **Thread exhaustion:** blindly creating a new thread for each async request.
2. **Thread creation overhead:** threads are not reused, so creation and destruction are extra work.
3. **High memory usage:** many threads use lots of memory and degrade performance.

(Spring Boot 3.2+ can also run this default on virtual threads with `spring.threads.virtual.enabled=true`, which removes the cost of thread creation, but the pool still has no size limit.)

### Naming the executor on `@Async`

Whenever we define our own Java `ThreadPoolExecutor`, **always specify the bean name in `@Async`:**

```java
@Component
public class UserService {

    @Async("taskPoolExecutor")          // the bean name of our executor
    public void asyncMethodTest() {
        System.out.println("inside asyncMethodTest: " + Thread.currentThread().getName());
    }
}
```

Output: `MyThread-1`, `MyThread-2`, ... from our own pool.

### Always use our executor as the default

*"I don't want all this confusion (use case 1, 2, 3). I always want my executor as the default one, even if someone uses plain `@Async`."* Implement `AsyncConfigurer`:

```java
@Configuration
@EnableAsync
public class AppConfig implements AsyncConfigurer {

    @Override
    public Executor getAsyncExecutor() {
        int minPoolSize = 2, maxPoolSize = 4, queueSize = 3;
        return new ThreadPoolExecutor(minPoolSize, maxPoolSize, 1, TimeUnit.HOURS,
                new ArrayBlockingQueue<>(queueSize), new CustomThreadFactory());
    }
}
```

Now plain `@Async` always uses this executor (`MyThread-1`, `MyThread-2`, ...), not `SimpleAsyncTaskExecutor`.

## 4. Summary

| Situation | Executor used by plain `@Async` |
|---|---|
| nothing defined | Boot's `applicationTaskExecutor` (core 8, **unbounded** max and queue): not recommended |
| a `ThreadPoolTaskExecutor` / `TaskExecutor` bean | **that bean** (recommended) |
| a java `Executor` bean not named `taskExecutor` | `SimpleAsyncTaskExecutor` (new thread each time): avoid |
| `AsyncConfigurer.getAsyncExecutor()` | **that executor** always |
| `@Async("beanName")` | exactly that bean |

**In simple words:** `@Async` hands the method to another worker so the caller does not wait. Who the worker is depends on the pool Spring finds. The built-in pool has no real limits, so define your own pool with sensible core, max and queue sizes, and name it.

---

<!-- nav -->
⬅ [14 Spring Boot – @Transactional, Part 3: Isolation Levels and Locking](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/14_Transactional_Part3_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [16 Spring Boot – @Async, Part 2: Conditions, Transactions, Return Types and Exceptions](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/16_Async_Annotation_Part2_Notes.md) ➡
<!-- nav -->
