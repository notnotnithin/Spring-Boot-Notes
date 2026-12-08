# Spring Boot – @Transactional, Part 2: Transaction Managers and Propagation (Spring Boot #13)

<!-- nav -->
⬅ [12 Spring Boot – @Transactional, Part 1: Why Transactions and How @Transactional Works](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/12_Transactional_Part1_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [14 Spring Boot – @Transactional, Part 3: Isolation Levels and Locking](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/14_Transactional_Part3_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1BhvfTIqMuOBMNDmrtDrLhmrt3X5V9D14/view?usp=drive_link (typed notes), handwritten version https://drive.google.com/file/d/1cpN5lZTg9fV_k006IHRi0WoHUG48yzOR/view?usp=drive_link. Propagation behaviour was verified by running it on Spring Boot 3.5 with H2.

## 1. Hierarchy of transaction managers

![Hierarchy](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/13_Transactional_Part2_Notes-01.png)

| Type | Role |
|---|---|
| `TransactionManager` (interface) | the root marker |
| `PlatformTransactionManager` (interface, extends `TransactionManager`) | has **3 methods:** `getTransaction`, `commit`, `rollback` |
| `AbstractPlatformTransactionManager` (abstract class) | provides the **default implementation** of those 3 methods |
| `DataSourceTransactionManager` (concrete) | for **JDBC** (Java Database Connectivity) |
| `HibernateTransactionManager` (concrete) | for Hibernate |
| `JpaTransactionManager` (concrete) | for **JPA** (Java Persistence API) |
| `JtaTransactionManager` (concrete) | for **JTA** (Java Transaction API): manages **distributed transactions** |

The first ones all manage a **LOCAL transaction** (one database); JTA manages **distributed** transactions across resources.

Based on the underlying data source used (JDBC or JPA, etc.), **Spring Boot chooses the appropriate transaction manager** automatically (with `spring-boot-starter-data-jpa` it is `JpaTransactionManager`).

**In simple words:** the transaction manager is the person who actually says "begin", "commit" or "rollback" to the database. Spring has one for each way of talking to a DB.

## 2. Two ways to manage transactions

```
Transaction Management
 ├── Declarative:  through annotation (@Transactional)
 └── Programmatic: through code, flexible but difficult to maintain
```

### 2.1 Declarative

```java
@Component
public class User {

    @Transactional
    public void updateUser() {
        System.out.println("UPDATE QUERY TO update the user db values");
    }
}
```

Here, based on the underlying data source (JDBC, JPA, ...), Spring Boot chooses the appropriate transaction manager. If you define more than one, name the one to use:

```java
@Configuration
public class AppConfig {

    @Bean
    public DataSource dataSource() {
        DriverManagerDataSource dataSource = new DriverManagerDataSource();
        dataSource.setDriverClassName("org.h2.Driver");
        dataSource.setUrl("jdbc:h2:mem:testdb");
        dataSource.setUsername("sa");
        dataSource.setPassword("");
        return dataSource;
    }

    @Bean
    public PlatformTransactionManager userTransactionManager(DataSource dataSource) {
        return new DataSourceTransactionManager(dataSource);
    }
}

@Component
public class UserDeclarative {

    @Transactional(transactionManager = "userTransactionManager")
    public void updateUserProgrammatic() {
        // SOME DB OPERATIONS
        System.out.println("Insert Query ran");
        System.out.println("Update Query ran");
    }
}
```

### 2.2 Programmatic

Why is it flexible? You decide in code exactly where a transaction begins, commits or rolls back, with your own settings, even inside a method that is not `@Transactional`. Why is it hard to maintain? The begin/commit/rollback code is repeated everywhere.

**Approach 1: using `PlatformTransactionManager` directly**

```java
@Component
public class UserDeclarative {

    @Autowired
    UserDAO userDAOobj;

    @Transactional
    public void updateUser() {
        System.out.println("Is transaction active: "
                + TransactionSynchronizationManager.isActualTransactionActive());
        System.out.println("Current transaction name: "
                + TransactionSynchronizationManager.getCurrentTransactionName());
        System.out.println("Some initial DB operation");
        userDAOobj.dbOperationWithRequiredPropagationUsingProgrammaticApproach1();
        System.out.println("Some final DB operation");
    }

    public void updateUserFromNonTransactionalMethod() {
        System.out.println("Is transaction active: "
                + TransactionSynchronizationManager.isActualTransactionActive());
        System.out.println("Current transaction name: "
                + TransactionSynchronizationManager.getCurrentTransactionName());
        System.out.println("Some initial DB operation");
        userDAOobj.dbOperationWithRequiredPropagationUsingProgrammaticApproach1();
        System.out.println("Some final DB operation");
    }
}

@Component
public class UserDAO {

    PlatformTransactionManager userTransactionManager;

    UserDAO(PlatformTransactionManager userTransactionManager) {
        this.userTransactionManager = userTransactionManager;
    }

    /**
     * if parent transaction is present: use it
     * else: create a new transaction
     */
    public void dbOperationWithRequiredPropagationUsingProgrammaticApproach1() {

        DefaultTransactionDefinition transactionDefinition = new DefaultTransactionDefinition();
        transactionDefinition.setName("Testing REQUIRED propagation");
        transactionDefinition.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRED);

        TransactionStatus status = userTransactionManager.getTransaction(transactionDefinition);
        try {
            // EXECUTE operation
            System.out.println("Propagation.REQUIRED: Is transaction active: "
                    + TransactionSynchronizationManager.isActualTransactionActive());
            System.out.println("Propagation.REQUIRED: Current transaction name: "
                    + TransactionSynchronizationManager.getCurrentTransactionName());
            userTransactionManager.commit(status);
        } catch (Exception e) {
            userTransactionManager.rollback(status);
        }
    }
}
```

Output when called from the `@Transactional` method (REQUIRED joins the parent: the transaction name is the **method of the declarative transaction**):

```
Is transaction active: true
Current transaction name: com.conceptandcoding.learningspringboot.TransactionManagement.UserDeclarative.updateUser
Some initial DB operation
Propagation.REQUIRED: Is transaction active: true
Propagation.REQUIRED: Current transaction name: ...UserDeclarative.updateUser
Some final DB operation
```

Output when called from the **non transactional** method (a new transaction is created, with the name we set):

```
Is transaction active: false
Current transaction name: null
Some initial DB operation
Propagation.REQUIRED: Is transaction active: true
Propagation.REQUIRED: Current transaction name: Testing REQUIRED propagation
Some final DB operation
```

**Approach 2: using `TransactionTemplate`** (less boilerplate: commit and rollback are done for you)

```java
@Configuration
public class AppConfig {

    @Bean
    public TransactionTemplate transactionTemplate(PlatformTransactionManager userTransactionManager) {
        return new TransactionTemplate(userTransactionManager);
    }
}

@Component
public class UserDAO {

    TransactionTemplate transactionTemplate;

    UserDAO(TransactionTemplate transactionTemplate) {
        this.transactionTemplate = transactionTemplate;
    }

    /**
     * if parent transaction is present: use it
     * else: create a new transaction
     */
    public void dbOperationWithRequiredPropagationUsingProgrammaticApproach2() {

        transactionTemplate.setName("TRANSACTION TEMPLATE REQUIRED PROPAGATION");
        transactionTemplate.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRED);

        transactionTemplate.execute((TransactionStatus status) -> {
            // EXECUTE operation
            System.out.println("Propagation.REQUIRED: Is transaction active: "
                    + TransactionSynchronizationManager.isActualTransactionActive());
            System.out.println("Propagation.REQUIRED: Current transaction name: "
                    + TransactionSynchronizationManager.getCurrentTransactionName());
            return null;
        });
    }
}
```

`TransactionTemplate` commits when the callback returns, and rolls back when it throws a runtime exception or when you call `status.setRollbackOnly()`.

## 3. Propagation

When we try to create a new transaction, it first checks the **propagation** value that is set. It tells **whether we have to create a new transaction or not**, depending on whether a parent transaction already exists (for example, one `@Transactional` method calling another through a bean).

![Propagation matrix](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/13_Transactional_Part2_Notes-02.png)

### 3.1 `REQUIRED` (default)

```java
@Transactional(propagation = Propagation.REQUIRED)
```

```
if parent txn present:
    use it;
else:
    create a new transaction;
```

Both methods share **one** transaction: a failure in either rolls back both. Verified: an inner `REQUIRED` insert disappeared when the outer method failed.

### 3.2 `REQUIRES_NEW`

```java
@Transactional(propagation = Propagation.REQUIRES_NEW)
```

```
if parent txn present:
    suspend the parent txn;
    create a new txn and, once finished, resume the parent txn;
else:
    create a new transaction and execute the method;
```

The inner work **commits or rolls back on its own**, independent of the parent. Verified: the inner insert **survived** although the outer method failed. Typical use: an **audit log** which must be saved even if the main operation rolls back.

### 3.3 `SUPPORTS`

```java
@Transactional(propagation = Propagation.SUPPORTS)
```

```
if parent txn present:
    use it;
else:
    execute the method without any transaction;
```

(Verified: transaction active `false` when called plainly, `true` when called inside a transaction.)

### 3.4 `NOT_SUPPORTED`

```java
@Transactional(propagation = Propagation.NOT_SUPPORTED)
```

```
if parent txn present:
    suspend the parent txn;
    execute the method without any transaction;
    resume the parent txn;
else:
    execute the method without any transaction;
```

(Verified: transaction active `false` in both cases.)

### 3.5 `MANDATORY`

```java
@Transactional(propagation = Propagation.MANDATORY)
```

```
if parent txn present:
    use it;
else:
    throw exception;
```

Verified: `IllegalTransactionStateException: No existing transaction found for transaction marked with propagation 'mandatory'`.

### 3.6 `NEVER`

```java
@Transactional(propagation = Propagation.NEVER)
```

```
if parent txn present:
    throw exception;
else:
    execute the method without any transaction;
```

Verified: `IllegalTransactionStateException: Existing transaction found for transaction marked with propagation 'never'`. (The video's snippet shows `Propagation.MANDATORY` in this snippet's annotation; the description under it is the `NEVER` behaviour.)

## 4. Summary table

| Propagation | Parent transaction exists | No parent transaction |
|---|---|---|
| **REQUIRED** (default) | join it | create new |
| **REQUIRES_NEW** | suspend it, run in a new one, resume | create new |
| **SUPPORTS** | join it | run without transaction |
| **NOT_SUPPORTED** | suspend it, run without transaction, resume | run without transaction |
| **MANDATORY** | join it | **throw exception** |
| **NEVER** | **throw exception** | run without transaction |

> Propagation only has an effect when the call goes **through the Spring proxy** (one bean calling another bean). Calling a method of the same class with `this.` ignores `@Transactional` and its propagation completely.

**In simple words:** propagation answers "I am being called, someone may already have a transaction open. Do I join them, start my own, or refuse?"

---

<!-- nav -->
⬅ [12 Spring Boot – @Transactional, Part 1: Why Transactions and How @Transactional Works](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/12_Transactional_Part1_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [14 Spring Boot – @Transactional, Part 3: Isolation Levels and Locking](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/14_Transactional_Part3_Notes.md) ➡
<!-- nav -->
