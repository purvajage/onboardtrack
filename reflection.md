
# Reflection – OnboardTrack Development Journey

## 1. What Was Wrong at the Start?

At the beginning of the project, my main focus was on building dashboards to display calling statistics and employee performance. I initially thought that showing total calls, employee-wise performance and situation-wise distribution would be sufficient.

However, as I explored the requirements, I realised that displaying information alone would not solve the complete problem. The application also needed to support the actual workflow of employees and administrators.

One requirement that changed my initial understanding was the need for individual employee accounts and target assignment. This meant the application had to support not only analytics but also employee-level activities, call logging and follow-up management.

I also realised that calling activity and customer onboarding needed to be treated as separate analytical workflows because they represent different stages of the business process.

Another important consideration was data quality. Duplicate records, missing values, inconsistent call remarks and incorrect file imports could affect the accuracy of the analytics.

## 2. What Did I Decide to Cut?

During development, I had to prioritise the features that were most important to solving the problem.

I decided to focus on the core employee and administrator workflows rather than introducing unnecessary complexity. SQLite was selected for the initial database implementation because it was sufficient for the project's requirements.

I also chose a rule-based approach for call remark classification instead of implementing an advanced AI/ML classification system. This kept the classification logic easier to understand, test and modify.

I prioritised essential functionality such as authentication, call management, analytics and target tracking. Features that were not necessary for demonstrating the core workflow were postponed.

I also avoided introducing additional technologies that would increase development and maintenance effort without providing enough value to the initial application.

## 3. Where Did AI Help?

AI was useful as a development assistant during different stages of the project.

- **Architecture planning:** Helped explore how to divide the application into authentication, employee management, calling analytics and onboarding analytics modules.
- **Database design:** Helped understand database relationships and SQL queries for storing and retrieving application data.
- **Streamlit development:** Assisted with application pages, forms, navigation and dashboard components.
- **Data processing:** Helped investigate CSV and JSON import requirements.
- **Call classification:** Helped explore rule-based approaches for identifying different customer response situations.
- **Debugging:** Assisted in investigating Python errors, import issues and implementation problems.
- **Testing:** Helped plan test cases and understand how Pytest could validate application functionality.
- **Documentation:** Helped organise technical explanations and project setup instructions.

However, I still needed to review the suggestions, understand the code and verify whether the implementations worked correctly.

## 4. Where Did AI Waste Time?

Although AI helped speed up development, not every suggestion was useful.

Some suggestions introduced unnecessary architectural complexity. In other cases, generated code did not directly match the existing project structure and required modifications before integration.

I also realised that generating code quickly did not necessarily mean the feature was implemented correctly. I needed to understand the existing functions, check dependencies and investigate errors before accepting suggested changes.

At times, I spent additional time reviewing and correcting generated implementations instead of directly progressing with the required functionality.

This taught me that AI-generated code should be treated as a starting point rather than a final implementation. It still requires technical understanding, testing and verification.

## 5. What Did I Learn?

This project helped me understand that software development starts with understanding the problem rather than immediately selecting technologies.

I learned the importance of:

- Understanding the real workflow before designing an application.
- Breaking large requirements into smaller modules.
- Designing database structures around actual application requirements.
- Validating data before performing analysis.
- Handling duplicate, missing and inconsistent records.
- Testing application behaviour rather than relying only on successful execution.
- Reviewing AI-generated code and understanding its implementation.
- Taking responsibility for debugging and verifying the final application.

I also understood that a working application should solve a genuine problem, not simply contain multiple technologies or features.

## 6. What Would I Improve With More Time?

If I had additional development time, I would focus on improving reliability, usability and test coverage.

Some improvements I would consider are:

- Adding more comprehensive automated tests for authentication, call logging and data imports.
- Improving validation and error handling for uploaded files.
- Making call remark classification easier to review and correct manually.
- Improving follow-up tracking and overdue notifications.
- Strengthening database constraints and data consistency.
- Improving the interface based on actual employee feedback.
- Adding additional reporting and data export capabilities.

My priority would be to validate these improvements with users and ensure that they solve real workflow problems before introducing more complexity.

## Conclusion

Building OnboardTrack helped me understand the difference between developing a feature and solving an actual workflow problem. I learned to prioritise requirements, make practical technical decisions, investigate implementation issues and verify the behaviour of the application. I also learned that using AI effectively requires reviewing its suggestions and taking responsibility for the final code.
