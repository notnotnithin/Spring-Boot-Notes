# Spring Boot – @Transactional, Part 3: Isolation Levels and Locking (Spring Boot #14)

<!-- nav -->
⬅ [13 Spring Boot – @Transactional, Part 2: Transaction Managers and Propagation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/13_Transactional_Part2_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [15 Spring Boot – @Async, Part 1: Thread Pools and Executors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/15_Async_Annotation_Part1_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1gfLeLaRGyMpHLQ0B0voMirl2hGtmFqmM/view?usp=sharing (typed notes), handwritten version https://drive.google.com/file/d/1Ui4YIUhaFRuHyq600JfqDD1R5O4ZnjTq/view?usp=drive_link.

## 1. Isolation level

The isolation level tells **how the changes made by one transaction are visible to other transactions running in parallel.**

```java
@Transactional(propagation = Propagation.REQUIRED, isolation = Isolation.READ_COMMITTED)
public void updateUser() {
    // some operations here
}
```

| Isolation level | Dirty read | Non-repeatable read | Phantom read |
|---|---|---|---|
| `READ_UNCOMMITTED` | possible | possible | possible |
| `READ_COMMITTED` | **not possible** | possible | possible |
| `REPEATABLE_READ` | not possible | **not possible** | possible |
| `SERIALIZABLE` | not possible | not possible | **not possible** |

(The video table names the third level `REPEATABLE_COMMITTED` in one place; the real name is `REPEATABLE_READ`.)

The **default isolation level depends on the database** being used (`Isolation.DEFAULT` means "use the DB's default"). Most relational databases use `READ_COMMITTED` as default (PostgreSQL, Oracle, SQL Server), but it depends on DB to DB (MySQL InnoDB defaults to `REPEATABLE_READ`).

Higher isolation means fewer anomalies but **more locking and less concurrency.**

## 2. The three problems

### 2.1 Dirty read

**Transaction A reads the uncommitted data of another transaction.** If the other transaction gets **rolled back**, the uncommitted data read by A is known as a **dirty read.**

![Dirty read](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/14_Transactional_Part3_Notes-01.png)

| Time | Transaction A | Transaction B | DB row |
|---|---|---|---|
| T1 | | BEGIN, update status = booked (not committed) | `id 123 free` (in B's view: booked) |
| T2 | BEGIN, read row | | |
| T3 | gets `status = booked` | | |
| T4 | | ROLLBACK | `id 123 free` |

A acted on a value that never officially existed.

### 2.2 Non-repeatable read

If Transaction A **reads the same row several times** and there is a chance it gets a **different value**, it is the non-repeatable read problem.

```
A: BEGIN
A: read row ID=1            -> Free
B: change ID=1 to Booked, COMMIT
A: read row ID=1            -> Booked     (same row, different value)
A: COMMIT
```

### 2.3 Phantom read

If Transaction A **executes the same query several times** and the **set of rows returned differs**, it is the phantom read problem.

```
A: BEGIN
A: read rows where ID > 0 and ID < 5   -> 2 rows (ID 1, ID 3)
B: insert row ID=2, COMMIT
A: read rows where ID > 0 and ID < 5   -> 3 rows (ID 1, 2, 3)   (a phantom row appeared)
A: COMMIT
```

![Non-repeatable and phantom](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/14_Transactional_Part3_Notes-02.png)

The difference: non-repeatable read is about **an existing row changing** (an update), phantom read is about **new rows appearing** (an insert, or a delete).

## 3. How the database implements isolation: locking

Locking makes sure that **no other transaction updates the locked rows.**

- **Shared lock (S)**, also known as the **READ lock.**
- **Exclusive lock (X)**, also known as the **WRITE lock.**

| Lock held | Another Shared lock allowed? | Another Exclusive lock allowed? |
|---|---|---|
| Shared lock | **Yes** | No |
| Exclusive lock | No | No |

Many readers can read together; a writer needs to be alone.

### Locking strategy per isolation level

| Isolation level | Locking strategy |
|---|---|
| `READ_UNCOMMITTED` | **Read:** no lock acquired. **Write:** no lock acquired. |
| `READ_COMMITTED` | **Read:** shared lock, **released as soon as the read is done.** **Write:** exclusive lock, **kept till the end of the transaction.** |
| `REPEATABLE_READ` | **Read:** shared lock, **released only at the end of the transaction.** **Write:** exclusive lock, released only at the end of the transaction. |
| `SERIALIZABLE` | Same as repeatable read **plus a range lock**, released only at the end of the transaction. |

### How each level removes the problem (the video's timelines)

- **`READ_COMMITTED`:** T1 reads ID 1 (`free`) under a shared lock and releases it immediately. T2 takes the exclusive lock to update ID 1 and holds it until commit. A third transaction trying to read ID 1 while T2 is writing must **wait**, so it never sees uncommitted data: **no dirty read.** But T1 reading again later may see the committed new value: a non-repeatable read can still happen.
- **`REPEATABLE_READ`:** T1 keeps its shared lock on ID 1 until it finishes. T2's update (exclusive lock) has to **wait** until T1 commits or rolls back, so T1 always reads the same value: **no non-repeatable read.** But a **new row** (insert) is not covered by a lock on existing rows: a phantom can still happen.
- **`SERIALIZABLE`:** adds a **range lock** over the queried range (for example IDs `[1, 2, 3, 4]` for `ID > 0 and ID < 5`). An insert of `ID = 2` inside that range has to wait: **no phantom read.** Transactions behave as if they ran one after another.

(Real databases often implement these levels with **MVCC** snapshots instead of the pure lock scheme shown here, so exact behaviour differs per DB. For example MySQL InnoDB's `REPEATABLE_READ` also prevents most phantoms. The lock model above is the way to understand the idea.)

## 4. Also useful: timeout, read only and rollback rules

These were listed as "coming next" in Part 1; here is the short version (verified by running).

```java
@Transactional(timeout = 5)             // seconds
public void process() { ... }
```

- **Timeout:** if the transaction runs longer than the timeout, it is rolled back with `TransactionTimedOutException`. The check happens when the next database operation is made after the deadline, not by killing the thread.

```java
@Transactional(readOnly = true)
public List<Car> findAllCars() { ... }
```

- **Read only:** a **hint** to the transaction manager and the persistence provider that the method only reads. With JPA/Hibernate it skips dirty checking and flushing, which is faster, and some DB drivers route it to a read replica. It does **not** guarantee that a write fails (verified: a plain JDBC insert inside `readOnly = true` still succeeded on H2), so do not rely on it as a safety feature.

```java
@Transactional(rollbackFor = Exception.class)      // also roll back on checked exceptions
@Transactional(noRollbackFor = SomeBusinessException.class)
```

- **Rollback rules:** by default only unchecked exceptions roll back (see [12 Part 1](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/12_Transactional_Part1_Notes.md)).

## 5. Summary

| Concept | Remember |
|---|---|
| Dirty read | reading **uncommitted** data |
| Non-repeatable read | same **row**, different value on re-read |
| Phantom read | same **query**, different set of rows |
| `READ_COMMITTED` | stops dirty reads (the common default) |
| `REPEATABLE_READ` | also stops non-repeatable reads |
| `SERIALIZABLE` | also stops phantoms, slowest |
| Shared lock | many readers allowed |
| Exclusive lock | one writer, nobody else |

**In simple words:** isolation is a dial between "fast but others' half finished work may leak in" and "completely safe but everybody waits in a queue". Pick the lowest level that is still safe for your data.

---

<!-- nav -->
⬅ [13 Spring Boot – @Transactional, Part 2: Transaction Managers and Propagation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/13_Transactional_Part2_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [15 Spring Boot – @Async, Part 1: Thread Pools and Executors](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/15_Async_Annotation_Part1_Notes.md) ➡
<!-- nav -->
