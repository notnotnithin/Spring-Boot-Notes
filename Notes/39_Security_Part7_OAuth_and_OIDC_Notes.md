# Spring Boot – Security, Part 7: OAuth 2.0 vs OIDC and Registering the Client (Spring Boot #39)

<!-- nav -->
⬅ [38 Spring Boot – Security, Part 6: JWT Authentication Implementation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/38_Security_Part6_JWT_Implementation_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [40 Spring Boot – Security, Part 8: OAuth2 Login Implementation, Stateful and Stateless](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/40_Security_Part8_OAuth_Login_Implementation_Notes.md) ➡
<!-- nav -->

Sources: https://drive.google.com/file/d/1KyVQvaGbSFeMAl9cVgY27Zwgy68UevSn/view?usp=drive_link (the single Drive file titled "Security Part 8 (OAuth Authentication)", listed for both "Part 7 and Part 8"; this note covers its concepts and set up half, [40 OAuth Login Implementation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/40_Security_Part8_OAuth_Login_Implementation_Notes.md) covers the implementation half), the GitLab repository `interviewcodingpractise` (`learningspringboot/OAuth`), plus the handwritten Security notes https://drive.google.com/file/d/141vCj7skqYhz12hdTGAyYns6Kw1CFCvG/view?usp=drive_link (covering Security Parts 1 to 9). Client ids and secrets are left out of these notes and replaced by placeholders.

## 1. Recap: what is OAuth

**OAuth is an Open Authorization framework which enables secure third party access to user protected data.** (The "Sign up with Google / Facebook" buttons on a site are the everyday example.)

It has different **grant types:**

- **Authorization Code Grant** (the standard one for apps with a user and a browser)
- **Implicit Grant** (legacy, no longer recommended)
- **Client Credentials Grant** (machine to machine, no user)
- Password grant and others.

**Roles:**

| Role | Example |
|---|---|
| **Resource owner** | the user |
| **Client** (the third party app) | our Spring Boot application |
| **Authorization server** | Google, GitLab, Auth0, Keycloak |
| **Resource server** | the API holding the user's protected data |

### Quick recap of the Authorization Code Grant flow

1. The user opens the client app and chooses "log in with <provider>".
2. The client **redirects the user to the authorization server** (with its client id, requested scopes, redirect URI and a `state`).
3. The user **signs in and consents** at the authorization server.
4. The authorization server **redirects back** to the client's redirect URI with a one time **authorization code.**
5. The client **exchanges the code (plus its client secret) for tokens** directly with the authorization server (back channel).
6. The client uses the tokens (access token for the resource server APIs; ID token for authentication).

## 2. OAuth 2.0 vs OIDC

Before implementing user **authentication** with OAuth, let us understand the difference between OAuth and OIDC.

![OAuth vs OIDC](https://raw.githubusercontent.com/notnotnithin/Spring-Boot-Notes/main/Notes/diagrams/39_Security_Part7_OAuth_and_OIDC_Notes-01.png)

| # | Title | OAuth 2.0 | OIDC |
|---|---|---|---|
| 1 | Full form | Open Authorization | **OpenID Connect** |
| 2 | Purpose | Used for **authorization:** grant secure third party access to user protected data (for example a third party app showing my Google Calendar data) | An **authentication layer built on top of OAuth2:** enables a third party app to **verify the identity of the user** by an authorization server |
| 3 | Token generated | **Access token** (opaque or JWT) | **ID token (JWT) + access token** |
| 4 | Scope | `read` / `write`: request access to read or write resources. `profile`: basic profile info like name, picture. `email`: the user's email address | `openid` (**must**) plus `profile`, `email`, ... |

- The **access token** is used by the third party app to call the resource server's APIs to access user protected data. Many times access tokens are **opaque,** meaning only the authorization server can interpret and validate them.
- The **ID token is a JWT meant for the third party app,** and can be used to **authenticate the user** (it contains the minimal user information needed for authentication). There is also an access token to call the resource server's APIs if more user restricted data is required.
- **`openid` (must):** it indicates that the third party app is requesting an **ID token** (to authenticate the user). The ID token contains minimal information. If we need additional information, we use `scope=openid,profile` so the JWT also has some profile related info.

## 3. Step 1: register the third party app with the authorization server

Before anything works, our application (the client) must be **registered** with each authorization server we want to support (GitLab, Auth0, Google, ...). The provider's console asks for the application name and the **redirect URI** (`http://localhost:8080/login/oauth2/code/<registration_id>`), and gives back a **client id** and a **client secret.**

(Both GitLab (Applications) and Auth0 (Applications) have such a registration screen; the same idea applies to any provider.)

> Keep the client secret out of source control (environment variables, a secrets manager).

## 4. Spring Boot configuration

`pom.xml`:

```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-oauth2-client</artifactId>
</dependency>
```

`application.properties` (one block per provider; the part after `registration.` is the **registration id**):

```properties
# OAuth configurations

## GitLab
spring.security.oauth2.client.registration.gitlab.client-id=<your-gitlab-client-id>
spring.security.oauth2.client.registration.gitlab.client-secret=<your-gitlab-client-secret>
spring.security.oauth2.client.registration.gitlab.scope=openid
spring.security.oauth2.client.registration.gitlab.authorization-grant-type=authorization_code
spring.security.oauth2.client.registration.gitlab.redirect-uri=http://localhost:8080/login/oauth2/code/gitlab
spring.security.oauth2.client.provider.gitlab.authorization-uri=https://gitlab.com/oauth/authorize
spring.security.oauth2.client.provider.gitlab.token-uri=https://gitlab.com/oauth/token
spring.security.oauth2.client.provider.gitlab.issuer-uri=https://gitlab.com
spring.security.oauth2.client.provider.gitlab.jwk-set-uri=https://gitlab.com/oauth/discovery/keys

## Auth0
spring.security.oauth2.client.registration.auth0.client-id=<your-auth0-client-id>
spring.security.oauth2.client.registration.auth0.client-secret=<your-auth0-client-secret>
spring.security.oauth2.client.registration.auth0.scope=openid,profile
spring.security.oauth2.client.registration.auth0.authorization-grant-type=authorization_code
spring.security.oauth2.client.registration.auth0.redirect-uri=http://localhost:8080/login/oauth2/code/auth0
spring.security.oauth2.client.provider.auth0.authorization-uri=https://<your-tenant>.us.auth0.com/authorize
spring.security.oauth2.client.provider.auth0.token-uri=https://<your-tenant>.us.auth0.com/oauth/token
spring.security.oauth2.client.provider.auth0.issuer-uri=https://<your-tenant>.us.auth0.com/
spring.security.oauth2.client.provider.auth0.jwk-set-uri=https://<your-tenant>.us.auth0.com/.well-known/jwks.json
```

| Property | Meaning |
|---|---|
| `registration.<id>.client-id` / `client-secret` | the credentials from the registration step |
| `scope` | what we ask for (`openid` makes it OIDC) |
| `authorization-grant-type` | `authorization_code` |
| `redirect-uri` | where the provider sends the user back (must match the registration) |
| `provider.<id>.authorization-uri` | where our app redirects the user to sign in |
| `provider.<id>.token-uri` | where our app exchanges the code for tokens |
| `provider.<id>.issuer-uri` | the issuer (`iss` claim) of the ID tokens |
| `provider.<id>.jwk-set-uri` | the provider's public keys, used to verify the ID token signature |

(For well known providers (Google, GitHub, Okta, Facebook) Spring Boot already knows the provider URIs, so only `client-id` and `client-secret` are needed. For others, `issuer-uri` alone is often enough, Spring discovers the rest from `<issuer>/.well-known/openid-configuration`.)

The implementation (`SecurityConfig`, the flow filters, session versus stateless) continues in [40 OAuth Login Implementation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/40_Security_Part8_OAuth_Login_Implementation_Notes.md).

**In simple words:** OAuth says "this app may read your calendar" (permission). OIDC adds "and here is a signed card proving who you are" (identity). To use "Sign in with X", first register your app with X, and tell Spring Boot X's addresses and your app's id and secret.

---

<!-- nav -->
⬅ [38 Spring Boot – Security, Part 6: JWT Authentication Implementation](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/38_Security_Part6_JWT_Implementation_Notes.md) · [Index](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/00_Spring_Boot_Index.md) · [40 Spring Boot – Security, Part 8: OAuth2 Login Implementation, Stateful and Stateless](https://github.com/notnotnithin/Spring-Boot-Notes/blob/main/Notes/40_Security_Part8_OAuth_Login_Implementation_Notes.md) ➡
<!-- nav -->
