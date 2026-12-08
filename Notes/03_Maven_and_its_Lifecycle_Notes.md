# Spring Boot – Maven and its Lifecycle (Spring Boot #3)

<!-- nav -->
⬅ [02 Spring Boot – Project Setup and Layered Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/02_Setup_and_Layered_Architecture_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [04 Spring Boot – Web Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/04_Annotations_Notes.md) ➡
<!-- nav -->

Source: https://drive.google.com/file/d/11bGdZiUqQy54wB8p8RjMZDzV_7VwzFn9/view?usp=drive_link

## 1. What is Maven

- Maven is a **project management tool.** It helps developers with:
  - **Build generation**
  - **Dependency resolution**
  - **Documentation**, and so on
- Maven uses **POM (Project Object Model)** to achieve this.
- When the `mvn` command is given, it looks for **`pom.xml` in the current directory** and takes the needed configuration from it.

Standard project structure (what Maven expects):

```
learningspringboot            (your app name)
 ├── pom.xml
 └── src
     ├── main
     │   ├── java
     │   │   └── com/conceptandcoding/learningspringboot   (company name / app name)
     │   │       └── Application.java
     │   └── resources
     └── test
         └── java
```

### Maven vs Ant

Previously **Ant** was popular. With Ant we have to tell **what to do and also how to do it**:

```xml
<project default="compile">
    <target name="compile">
        <!-- some other properties here -->
        <javac destdir="provide your destination directory">
            <src>
                <pathelement location="src/main/java"/>
            </src>
        </javac>
    </target>
</project>
```

Maven is **convention based**: follow the standard structure and commands, and it already knows how to compile, test and package.

**In simple words:** Ant is a recipe where you write every step. Maven is a kitchen that already knows the steps for the standard dishes, you only list the ingredients (dependencies) in `pom.xml`.

## 2. Build lifecycle

![Lifecycle](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/03_Maven_and_its_Lifecycle_Notes-01.png)

A lifecycle is an ordered list of **phases.** Each phase has **goals** (tasks done by plugins) attached to it.

- If you run the **`package`** phase, **all its previous phases run first** (`validate`, `compile`, `test`, then `package`).
- If you run a **specific goal of a phase**, then all the goals of the previous phases **plus** the goals of the current phase that come before the one you named will run.

![Phases chain](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/03_Maven_and_its_Lifecycle_Notes-02.png)

### 2.1 `mvn validate`

**Validate:** verifies that the project structure is correct and all the information needed is present.

Maven already has the validate phase defined with its goal. If we want to **add more goals or tasks** to a phase, we use the `<build>` element and attach the goal to that phase. Example: running a checkstyle check in the validate phase:

```xml
<build>
    <plugins>
        <plugin>
            <groupId>org.apache.maven.plugins</groupId>
            <artifactId>maven-checkstyle-plugin</artifactId>
            <version>3.1.2</version>
            <executions>
                <execution>
                    <id>validate-checkstyle</id>
                    <phase>validate</phase>
                    <goals>
                        <goal>check</goal>
                    </goals>
                    <configuration>
                        <configLocation>mycodestyle.xml</configLocation>
                    </configuration>
                </execution>
            </executions>
        </plugin>
    </plugins>
</build>
```

### 2.2 `mvn compile`

**Compile:** compiles the source code. It validates and then compiles your code and puts the class files under `${project.basedir}/target/classes`.

```
learningspringboot
 ├── src
 └── target
     └── classes     <- after "mvn compile"
```

### 2.3 `mvn test`

**Test:** validates, compiles and then **runs the test cases** in your project (unit tests, using the Surefire plugin). Example test (`src/test/java`):

```java
@SpringBootTest
class SpringbootApplicationTests {

    @Test
    void contextLoads() {
        System.out.println("CONCEPT && CODING : TEST CASE RUNNING");
    }
}
```

Console result: the `Tests run: 1, Failures: 0, Errors: 0, Skipped: 0` line and `BUILD SUCCESS`. If a test fails, the build stops here and nothing later (package, install) runs.

### 2.4 `mvn package`

**Package:** first completes validate, compile and test, then runs the package phase which **generates the `.jar` or `.war` file** (in `target/`, for example `learningspringboot-0.0.1-SNAPSHOT.jar`).

### 2.5 `mvn verify`

**Verify:** runs **additional checks apart from the unit tests** to verify the quality and integrity of the package:

- Integration tests
- **Checksum verification**
- **Static code analysis**, for example finding an empty catch block, unused objects, duplicate code, etc. (plugins like PMD are attached to this phase with `<phase>verify</phase>` and a `<goal>check</goal>`).

### 2.6 `mvn install`

**Install:** installs the jar package in the **local Maven repository**, typically `~/.m2/repository` in your user home directory, so **other projects on your machine** can use it as a dependency.

The `.m2` folder can also have a `settings.xml` with the location of the local repository:

```xml
<settings>
    <!-- Local repository: where downloaded artifacts and installed jars are stored -->
    <localRepository>/path/to/local/repo</localRepository>
    <!-- some other configurations go here -->
</settings>
```

### 2.7 `mvn deploy`

**Deploy:** copies the final package to the **REMOTE repository** so that other developers and projects can share it. Remote repository details go in `pom.xml` (`<distributionManagement>`), and the credentials go in `settings.xml` (`<servers>`):

```xml
<!-- pom.xml -->
<distributionManagement>
    <repository>
        <id>my-remote-repo</id>
        <url>https://my-company-repo/releases</url>
    </repository>
</distributionManagement>

<!-- settings.xml -->
<servers>
    <server>
        <id>my-remote-repo</id>
        <username>user</username>
        <password>password</password>
    </server>
</servers>
```

If we do **not define the remote repository**, `mvn deploy` fails with an error saying the repository for deployment is not defined.

If we want to deploy to the **Maven Central repository** (`https://repo.maven.apache.org/maven2`): since it is public for **downloads**, no username and password are needed in `settings.xml` to **download** from it. (Publishing your own artifact to Central does need an account and signing.)

## 3. The three kinds of repositories

| Repository | Where | Used for |
|---|---|---|
| **Local** | `~/.m2/repository` | cache of every dependency Maven downloaded, plus what you `install` |
| **Central** | `https://repo.maven.apache.org/maven2` | the public default, dependencies are downloaded from here if not found locally |
| **Remote** (company) | your Nexus / Artifactory | `deploy` target, shared inside the team |

Dependency lookup order: **local, then remote/central.** Once downloaded, it stays in `.m2`.

## 4. Commands cheat sheet

| Command | What happens |
|---|---|
| `mvn validate` | check the project |
| `mvn compile` | + compile into `target/classes` |
| `mvn test` | + run unit tests |
| `mvn package` | + build jar/war |
| `mvn verify` | + extra checks |
| `mvn install` | + copy into `~/.m2` |
| `mvn deploy` | + upload to remote repo |
| `mvn clean` | delete the `target` folder (this is the separate **clean** lifecycle) |
| `mvn clean install` | clean first, then everything up to install (the usual full build) |
| `mvn clean package -DskipTests` | build the jar without running tests |

**In simple words:** the phases are a conveyor belt: check, compile, test, wrap into a jar, inspect, put on your shelf, ship to the warehouse. Stopping at any station runs all the stations before it.

---

<!-- nav -->
⬅ [02 Spring Boot – Project Setup and Layered Architecture](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/02_Setup_and_Layered_Architecture_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [04 Spring Boot – Web Annotations](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/04_Annotations_Notes.md) ➡
<!-- nav -->
