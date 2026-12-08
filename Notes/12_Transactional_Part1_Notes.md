# Spring Boot – @Transactional, Part 1: Why Transactions and How @Transactional Works (Spring Boot #12)

<!-- nav -->
⬅ [11 Spring Boot – AOP (Aspect Oriented Programming)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [13 Spring Boot – @Transactional, Part 2: Transaction Managers and Propagation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/13_Transactional_Part2_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/19zlghPGjkqcoF0hmIZlXsUdozTA5tfkl/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/194qNz7zM-QKN07mGjePwPNBiezXipQKx/view?usp=drive_link. The behaviour described in Parts 1 to 3 was checked by running it on Spring Boot 3.5 with H2.

## 1. Critical section and the need for a transaction

**Critical section:** a code segment where **shared resources are being accessed and modified.**

Example: a car booking.

```
Car DB:   ID = 1001, Status = Available

Read the car row with id 1001
If Status is Available:
    Update it to Booked
```

When **multiple requests** try to access this critical section at the same time, **data inconsistency** can happen (two users both read `Available`, both book it).

The solution is the usage of a **TRANSACTION.** It helps to achieve the **ACID** properties.

| Letter | Property | Meaning |
|---|---|---|
| **A** | Atomicity | All operations within a transaction complete successfully, **or the entire transaction is rolled back.** Example: debit A by 5 Rs and credit B by 5 Rs: if the credit fails, the debit is rolled back (A is back to 10, B stays 20). |
| **C** | Consistency | The DB state **before and after** the transaction must be consistent only (the total money is the same: A + B = 30 before, 5 + 25 = 30 after). |
| **I** | Isolation | Even if multiple transactions run **in parallel, they do not interfere** with each other (Txn 1, Txn 2, Txn 3 all updating A do not corrupt each other). |
| **D** | Durability | A **committed** transaction is **never lost** despite a system failure or crash. |

```
BEGIN_TRANSACTION:
    - Debit from A
    - Credit to B
    if all success:
        COMMIT;
    else
        ROLLBACK;
END_TRANSACTION;
```

**In simple words:** a transaction is "all or nothing". Either every step of the work is saved, or none of it is, and other people never see it half done.

## 2. `@Transactional` in Spring Boot

Steps:

**1. Add the dependency** in `pom.xml` (it depends on the DB we use; here a relational DB). **Spring Boot Data JPA** helps to interact with relational databases without writing much code:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-data-jpa</artifactId>
</dependency>
```

A **database driver dependency** is also required (covered in the JPA topics).

**2. Activate transaction management** with `@EnableTransactionManagement` in the main class. (Spring Boot generally **auto configures** it, so we do not need to add it ourselves.)

```java
@SpringBootApplication
@EnableTransactionManagement
public class SpringbootApplication {
    public static void main(String[] args) {
        SpringApplication.run(SpringbootApplication.class, args);
    }
}
```

**3. Put `@Transactional`:**

| At class level | At method level |
|---|---|
| The transaction applies to **all public methods** of the class | The transaction applies to that **particular method only** |

```java
@Transactional                        // class level: every public method
public class CarService {

    public void updateCar() {
        // this method gets executed within a transaction
    }

    public void updateBulkCars() {
        // this method gets executed within a transaction
    }

    private void helperMethod() { }   // not covered (private)
}
```

```java
public class CarService {

    @Transactional                    // method level
    public void updateBulkCars() {
        // this method gets executed within a transaction
    }
}
```

## 3. How `@Transactional` works internally: AOP

Transaction management in Spring Boot **uses AOP** (see [11 AOP](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md)):

1. It uses a **pointcut expression** to find the methods or classes which have `@Transactional`, like `@within(org.springframework.transaction.annotation.Transactional)` (and `@annotation(...)` for methods).
2. Once the pointcut matches, an **`Around` type advice** runs. The advice **invokes the `invokeWithinTransaction` method** present in the **`TransactionInterceptor`** class. It executes before and after the join point.

![Flow](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/12_Transactional_Part1_Notes-01.png)

```java
@RestController
@RequestMapping(value = "/api/")
public class UserController {

    @Autowired
    User user;

    @GetMapping(path = "/updateUser")
    public String updateUser() {
        user.updateUser();
        return "user is updated successfully";
    }
}

@Component
public class User {

    @Transactional
    public void updateUser() {
        System.out.println("UPDATE QUERY TO update the user db values");
        // some more code here too in this method, skipped to avoid confusion
    }
}
```

What actually runs (conceptually):

```
BEGIN TRANSACTION
    YOUR TASK (the body of updateUser)
        any failure   -> ROLLBACK
        all success   -> COMMIT the transaction
```

### Rollback rules (important, verified by running)

| What the method does | Result |
|---|---|
| returns normally | **commit** |
| throws an **unchecked** exception (`RuntimeException`, `Error`) | **rollback** |
| throws a **checked** exception (`Exception`, `IOException`, ...) | **commit** (by default!) |
| throws a checked exception and `@Transactional(rollbackFor = Exception.class)` | **rollback** |
| inner `@Transactional` method (joined) throws, the outer catches it and continues | the transaction is already marked rollback-only, so the outer commit fails with `UnexpectedRollbackException` |

### Pitfalls that come from the proxy design

- **Self invocation:** calling a `@Transactional` method of the same class with `this.method()` bypasses the proxy, so **no transaction** is started (verified: `isActualTransactionActive` was `false`). Call it from another bean.
- Only **public** methods of **Spring beans** are covered (for proxy based AOP).
- `@Transactional` on a method that nobody calls through the Spring proxy (like `new CarService().updateCar()`) does nothing.

## 4. What we will see next

- Transaction context and **Transaction Manager**: programmatic and declarative ([13 Part 2](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/13_Transactional_Part2_Notes.md))
- **Propagation:** REQUIRED, REQUIRES_NEW, SUPPORTS, NOT_SUPPORTED, MANDATORY, NEVER ([13 Part 2](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/13_Transactional_Part2_Notes.md))
- **Isolation level:** READ UNCOMMITTED, READ COMMITTED, REPEATABLE READ, SERIALIZABLE ([14 Part 3](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/14_Transactional_Part3_Notes.md))
- Transaction timeout and read only transactions (covered briefly at the end of [14 Part 3](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/14_Transactional_Part3_Notes.md))

---

<!-- nav -->
⬅ [11 Spring Boot – AOP (Aspect Oriented Programming)](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/11_AOP_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [13 Spring Boot – @Transactional, Part 2: Transaction Managers and Propagation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/13_Transactional_Part2_Notes.md) ➡
<!-- nav -->
