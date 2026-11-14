# DBBL Core Auth Service Architecture

Core Authentication, Dynamic OTP Engine, and Real-Time Fund Transfer Service designed for enterprise banking and Mobile Financial Services (MFS) integration.

## Architecture Workflow
```text
[ Client App ] --- ( ID + Phone + Password ) ---> [ API Gateway ] ---> [ Auth Service ]
                                                                             |
                                                                    ( Verify Credentials )
                                                                             |
                                                                     [ DB Validation ]
                                                                             |
[ Access Token ] <--- ( Verify OTP ) <--- [ Send SMS OTP ] <-----------------+
