# Spring Boot – Project Setup and Layered Architecture (Spring Boot #2)

<!-- nav -->
⬅ [01 Spring Boot – Introduction: Servlets, Spring, Spring MVC and Spring Boot](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/01_Introduction_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [03 Spring Boot – Maven and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/03_Maven_and_its_Lifecycle_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/1R4N4COx9zqW733io4mL5NSZtlQGOvLJo/view?usp=drive_link

## 1. Setting up the project

1. Go to **Spring Initializr**: `start.spring.io`.
2. Fill in the form:

| Field | Value used |
|---|---|
| Project | Maven |
| Language | Java |
| Spring Boot | 3.2.3 (pick a released version, not SNAPSHOT or M1 milestones) |
| Group | `com.conceptandcoding` |
| Artifact | `learningspringboot` |
| Name | `springboot application` |
| Description | `project for learning spring boot` |
| Package name | `com.conceptandcoding.learningspringboot` |
| Packaging | Jar |
| Java | 17 |
| Dependencies | **Spring Web** (build web applications including RESTful APIs using Spring MVC; uses Apache Tomcat as the default embedded container) |

3. **Generate**, unzip, and open the project in the IDE. It is a ready Maven project with a `pom.xml` and an application class with `@SpringBootApplication` (see [01 Introduction](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/01_Introduction_Notes.md)).

**In simple words:** Spring Initializr is a form that writes the project skeleton and the `pom.xml` for you.

## 2. Layered architecture

Real applications are split into layers so each part has one job.

![Layered architecture](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/02_Setup_and_Layered_Architecture_Notes-01.png)

| Layer | Job |
|---|---|
| **Controller** | Talks to the clients. Receives the HTTP request, passes the data on, returns the response. No business logic. |
| **Service** | The **business logic.** Calls repositories, applies the rules, converts between DTO and entity. |
| **Repository** | Talks to the **database** only (queries, save, delete). |

Around the layers there are shared packages:

| Package | What lives there |
|---|---|
| **DTO** | Data Transfer Objects: the shape of the request and response. They travel between the client and the controller/service. |
| **Entity** | Objects that map to database tables. Used by the repository layer. |
| **Utility** | Helper classes used by any layer. |
| **Configuration** | Configuration classes (beans, security, and so on). |

A typical package layout:

```
com.conceptandcoding.learningspringboot
 ├── controller   PaymentController
 ├── service      PaymentService
 ├── repository   PaymentRepository
 ├── dto          PaymentRequest, PaymentResponse
 ├── entity       PaymentEntity
 ├── util
 └── configuration
```

### Example: one request through the layers

```java
@RestController
@RequestMapping("/api")
public class PaymentController {

    @Autowired
    PaymentService paymentService;

    @GetMapping("/payment")
    public PaymentResponse getPaymentDetails(@RequestBody PaymentRequest paymentRequest) {
        // Clean the incoming data (the DTO), never expose the entity to the client
        return paymentService.getPaymentDetails(paymentRequest);
    }
}
```

```java
@Service
public class PaymentService {

    @Autowired
    PaymentRepository paymentRepository;

    public PaymentResponse getPaymentDetails(PaymentRequest request) {

        PaymentEntity paymentEntity = paymentRepository.getPaymentById(request.getPaymentId());

        // Convert the entity into the DTO that goes back to the client
        PaymentResponse response = new PaymentResponse();
        response.setPaymentId(paymentEntity.getPaymentId());
        response.setCurrency(paymentEntity.getCurrency());
        response.setAmount(paymentEntity.getAmount());
        return response;
    }
}
```

```java
@Repository
public class PaymentRepository {

    public PaymentEntity getPaymentById(String paymentId) {
        // connect with the DB and fetch the data
        PaymentEntity payment = new PaymentEntity();
        payment.setPaymentId(paymentId);
        payment.setCurrency("INR");
        payment.setAmount(100.00);
        return payment;
    }
}
```

The flow is always `Client -> Controller -> Service -> Repository -> DB` and back. Each layer only knows the layer next to it.

**Why layers?**

- **Separation of concerns:** a change in how data is stored touches only the repository.
- **Easy testing:** mock the repository to test the service, mock the service to test the controller.
- **Reuse:** many controllers can share one service.
- **DTO vs Entity:** the client sees only what the DTO allows, so internal columns (passwords, audit fields) never leak.

**In simple words:** the controller is the receptionist, the service is the manager who decides, the repository is the clerk who fetches files from the store room (DB). Nobody skips a level.

---

<!-- nav -->
⬅ [01 Spring Boot – Introduction: Servlets, Spring, Spring MVC and Spring Boot](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/01_Introduction_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [03 Spring Boot – Maven and its Lifecycle](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/03_Maven_and_its_Lifecycle_Notes.md) ➡
<!-- nav -->
