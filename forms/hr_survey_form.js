/**
 * Google Apps Script to auto-create the HR Repetitive Queries Survey.
 *
 * HOW TO USE:
 * 1. Go to https://script.google.com
 * 2. Create a new project
 * 3. Paste this entire script
 * 4. Click Run -> createHRSurvey
 * 5. Authorize when prompted
 * 6. Check your Google Drive for the new form
 */

function createHRSurvey() {
  var form = FormApp.create("HR Chatbot — Query & Workflow Automation Survey");

  form.setDescription(
    "Help us build a smarter HR assistant!\n\n" +
      "We're building an AI-powered HR chatbot that can not only answer questions, but also " +
      "take actions on behalf of employees — like applying for leave, submitting claims, " +
      "setting out-of-office, checking balances, and more.\n\n" +
      "This survey helps us understand:\n" +
      "  1. What repetitive queries you handle\n" +
      "  2. What manual workflows could be automated\n" +
      "  3. What systems the chatbot should connect to\n\n" +
      "Your responses will directly shape what the bot can do.\n\n" +
      "Estimated time: 10-12 minutes"
  );

  form.setConfirmationMessage(
    "Thank you for your input! Your responses will help us build a better HR assistant for everyone."
  );

  form.setAllowResponseEdits(true);
  form.setLimitOneResponsePerUser(false);

  // ═══════════════════════════════════════════════════════════════════
  // Section 1: About You
  // ═══════════════════════════════════════════════════════════════════

  form.addSectionHeaderItem()
    .setTitle("Section 1: About You")
    .setHelpText("Basic info so we can understand query patterns across teams and locations.");

  form.addTextItem()
    .setTitle("Your Name")
    .setRequired(true);

  form.addTextItem()
    .setTitle("Email Address")
    .setRequired(true)
    .setHelpText("Your company email address");

  form.addTextItem()
    .setTitle("Organisation / Client Name")
    .setRequired(true);

  form.addListItem()
    .setTitle("Your HR Sub-function")
    .setRequired(true)
    .setChoiceValues([
      "HR Generalist",
      "Recruitment / Talent Acquisition",
      "Payroll & Compensation",
      "Benefits Administration",
      "Employee Relations",
      "Learning & Development",
      "Compliance & Policy",
      "HR Operations / Shared Services",
      "HRBP (HR Business Partner)",
      "Other"
    ]);

  form.addTextItem()
    .setTitle("If you selected 'Other' above, please specify");

  // ═══════════════════════════════════════════════════════════════════
  // Section 2: Query Volume & Channels
  // ═══════════════════════════════════════════════════════════════════

  form.addSectionHeaderItem()
    .setTitle("Section 2: Query Volume & Channels")
    .setHelpText("Help us understand the scale and how employees currently reach you.");

  form.addListItem()
    .setTitle("On average, how many employee queries do you handle per week?")
    .setRequired(true)
    .setChoiceValues([
      "Fewer than 10",
      "10 – 25",
      "26 – 50",
      "51 – 100",
      "More than 100"
    ]);

  form.addCheckboxItem()
    .setTitle("Through which channels do employees typically reach you? (Select all that apply)")
    .setRequired(true)
    .setChoiceValues([
      "Email",
      "Slack / Teams / Chat",
      "Phone calls",
      "Walk-ins / In-person",
      "HRIS portal / Ticketing system",
      "WhatsApp or personal messaging",
      "Other"
    ]);

  form.addListItem()
    .setTitle("What percentage of queries you receive would you consider repetitive?")
    .setRequired(true)
    .setChoiceValues([
      "Less than 25%",
      "25% – 50%",
      "51% – 75%",
      "More than 75%"
    ]);

  // ═══════════════════════════════════════════════════════════════════
  // Section 3: Repetitive Queries by HR Category
  // (Aligned to: Onboarding, Benefits, Claims & Reimbursements,
  //  Time & Attendance, Payroll, Employee Records,
  //  Performance Management, Offboarding, General Inquiries)
  // ═══════════════════════════════════════════════════════════════════

  form.addSectionHeaderItem()
    .setTitle("Section 3: Repetitive Queries by HR Category")
    .setHelpText(
      "Rate how frequently you receive repetitive queries in each category.\n" +
      "1 = Rarely / Never, 5 = Multiple times daily"
    );

  var categories = [
    // Onboarding
    "Onboarding — Joining documents checklist, induction schedule, IT setup, buddy/mentor assignment, first-day logistics",
    // Benefits
    "Benefits — Health insurance coverage, PF/EPF details, gratuity, wellness programs, dependant enrollment",
    // Claims & Reimbursements
    "Claims & Reimbursements — Medical claim submission, travel expense claims, reimbursement status, receipt requirements, claim limits",
    // Time & Attendance
    "Time & Attendance — Leave balance enquiry, leave application process, WFH requests, holiday calendar, comp-off, shift timings, regularisation",
    // Payroll
    "Payroll — Salary breakup, payslip access, tax deductions (TDS/IT), bonus/incentive queries, salary credit date",
    // Employee Records
    "Employee Records — Personal info update (address, bank, emergency contact), employment verification, experience/relieving letters, salary certificates",
    // Performance Management
    "Performance Management — Appraisal cycle dates, self-assessment process, rating scale, promotion criteria, goal setting",
    // Offboarding
    "Offboarding — Resignation process, notice period, full & final settlement, exit interview, asset return, last working day",
    // General Inquiries
    "General Inquiries — Company policies (dress code, code of conduct), referral program, L&D/training, org announcements, IT/access issues"
  ];

  categories.forEach(function (cat) {
    form.addScaleItem()
      .setTitle(cat)
      .setBounds(1, 5)
      .setLabels("Rarely / Never", "Multiple times daily")
      .setRequired(true);
  });

  // ═══════════════════════════════════════════════════════════════════
  // Section 4: Top Repetitive Questions (Free Text)
  // ═══════════════════════════════════════════════════════════════════

  form.addSectionHeaderItem()
    .setTitle("Section 4: Actual Questions You Hear Repeatedly")
    .setHelpText(
      "Please list the exact questions (or close paraphrases) that employees ask you most often. " +
      "The more specific you are, the better we can train the chatbot."
    );

  form.addParagraphTextItem()
    .setTitle("List your TOP 5 most frequently asked questions")
    .setRequired(true)
    .setHelpText(
      "Example:\n" +
      "1. How many casual leaves do I have left?\n" +
      "2. How do I apply for work from home?\n" +
      "3. When will I get my salary slip?\n" +
      "4. What is the notice period for my role?\n" +
      "5. How do I claim medical reimbursement?"
    );

  form.addParagraphTextItem()
    .setTitle("List any additional repetitive questions (beyond the top 5)")
    .setHelpText("No limit — the more the better!");

  form.addParagraphTextItem()
    .setTitle("Are there seasonal or time-bound questions that spike at certain times?")
    .setHelpText(
      "e.g., tax declaration questions in Jan-Mar, appraisal queries in Q4, " +
      "open enrollment questions in November, etc."
    );

  // ═══════════════════════════════════════════════════════════════════
  // Section 5: Workflow Automation & Agentic Actions
  // ═══════════════════════════════════════════════════════════════════

  form.addSectionHeaderItem()
    .setTitle("Section 5: Workflow Automation — Beyond Just Answering Questions")
    .setHelpText(
      "Our chatbot won't just answer questions — it can also perform actions for employees. " +
      "For example, an employee says \"I want to take leave from Feb 17-21\" and the bot:\n" +
      "  - Checks the holiday calendar and leave balance automatically\n" +
      "  - Submits the leave request\n" +
      "  - Offers to set an out-of-office reply and block the calendar\n\n" +
      "Help us identify which workflows to automate first."
    );

  // ── 5a: Time & Attendance workflows ──

  form.addCheckboxItem()
    .setTitle("Time & Attendance — Which tasks should the bot handle for employees? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "Apply for leave (casual, sick, earned, etc.) via chat",
      "Check remaining leave balance",
      "Show the holiday calendar for their location",
      "Auto-detect holidays and adjust leave days (like in the example above)",
      "Apply for work-from-home or comp-off",
      "Regularise attendance (missed punch-in/out)",
      "Set out-of-office reply and block calendar when on leave",
      "Notify manager automatically for leave approval",
      "Show attendance summary for the month"
    ]);

  // ── 5b: Claims & Reimbursement workflows ──

  form.addCheckboxItem()
    .setTitle("Claims & Reimbursements — Which tasks should the bot handle? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "Submit a medical/expense claim with receipt upload",
      "Check claim status and pending approvals",
      "Show reimbursement policy limits and eligible categories",
      "Remind employees about pending/incomplete claims",
      "Auto-route claims to the right approver",
      "Provide tax-saving claim suggestions (HRA, 80C, etc.)"
    ]);

  // ── 5c: Payroll workflows ──

  form.addCheckboxItem()
    .setTitle("Payroll — Which tasks should the bot handle? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "Share payslip / salary breakup on request",
      "Explain tax deductions in simple language",
      "Show bonus/incentive calculation details",
      "Help with investment declaration submission",
      "Notify when salary is credited",
      "Provide Form 16 / tax documents"
    ]);

  // ── 5d: Onboarding workflows ──

  form.addCheckboxItem()
    .setTitle("Onboarding — Which tasks should the bot handle for new joiners? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "Send pre-joining document checklist and track completion",
      "Share day-1 logistics (office location, reporting time, contact person)",
      "Guide through IT setup (laptop, email, VPN, software access)",
      "Assign and introduce buddy/mentor",
      "Schedule induction sessions automatically",
      "Collect signed documents and policy acknowledgements",
      "Answer new joiner FAQs (probation, benefits eligibility, etc.)"
    ]);

  // ── 5e: Employee Records & Documents ──

  form.addCheckboxItem()
    .setTitle("Employee Records — Which tasks should the bot handle? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "Update personal details (address, phone, emergency contact, bank account)",
      "Generate employment verification / experience letter on request",
      "Generate salary certificate / bonafide letter",
      "Track and remind about expiring documents (visa, ID proof, etc.)",
      "Show org chart / reporting manager details"
    ]);

  // ── 5f: Performance Management workflows ──

  form.addCheckboxItem()
    .setTitle("Performance Management — Which tasks should the bot handle? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "Remind about upcoming appraisal deadlines",
      "Guide through self-assessment / goal-setting process",
      "Share the rating scale and evaluation criteria",
      "Notify about review completion status",
      "Provide promotion / career path guidelines"
    ]);

  // ── 5g: Offboarding workflows ──

  form.addCheckboxItem()
    .setTitle("Offboarding — Which tasks should the bot handle? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "Guide through resignation / exit process step-by-step",
      "Show notice period and last working day calculation",
      "Track asset return checklist (laptop, ID card, etc.)",
      "Provide full & final settlement breakdown and timeline",
      "Schedule exit interview",
      "Trigger access revocation on last working day"
    ]);

  // ── 5h: Proactive / Smart Actions ──

  form.addCheckboxItem()
    .setTitle("Proactive Actions — Should the bot do any of these automatically? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "Send birthday / work anniversary wishes",
      "Remind about pending approvals (for managers)",
      "Alert about policy changes or company announcements",
      "Remind about upcoming deadlines (tax declaration, open enrollment, etc.)",
      "Suggest leave plans around long weekends / holidays",
      "Nudge employees to complete probation milestones",
      "Send weekly attendance / leave summary to managers"
    ]);

  // ═══════════════════════════════════════════════════════════════════
  // Section 6: Systems & Integrations
  // ═══════════════════════════════════════════════════════════════════

  form.addSectionHeaderItem()
    .setTitle("Section 6: Current Systems & Integrations")
    .setHelpText(
      "For the chatbot to take actions (not just answer questions), it needs to connect with your existing tools. " +
      "Help us understand your current tech stack."
    );

  form.addCheckboxItem()
    .setTitle("Which HR / business systems does your organisation currently use? (Select all)")
    .setRequired(true)
    .setChoiceValues([
      "HRIS — Keka",
      "HRIS — Darwinbox",
      "HRIS — BambooHR",
      "HRIS — Workday",
      "HRIS — SAP SuccessFactors",
      "HRIS — greytHR",
      "HRIS — ZingHR",
      "HRIS — Other",
      "Payroll — separate system (specify below)",
      "Attendance — biometric / geo-fencing system",
      "Google Workspace (Gmail, Calendar, Drive)",
      "Microsoft 365 (Outlook, Teams, Calendar)",
      "Slack",
      "Jira / Ticketing system",
      "None of the above / Manual processes"
    ]);

  form.addTextItem()
    .setTitle("If you selected 'Other' for HRIS or Payroll, please specify the system name(s)");

  form.addCheckboxItem()
    .setTitle("Which integrations would be MOST valuable for the chatbot? (Select top 3)")
    .setRequired(true)
    .setChoiceValues([
      "HRIS — to read/write leave, attendance, employee data",
      "Payroll system — to pull payslips, salary breakup, tax info",
      "Email (Gmail/Outlook) — to set out-of-office replies",
      "Calendar (Google/Outlook) — to block OOO, schedule meetings",
      "Slack / Teams — to send notifications and reminders",
      "Document storage (Drive/SharePoint) — to pull policy documents",
      "Ticketing system — to create and track HR tickets"
    ]);

  // ═══════════════════════════════════════════════════════════════════
  // Section 7: Answers & Source Documents
  // ═══════════════════════════════════════════════════════════════════

  form.addSectionHeaderItem()
    .setTitle("Section 7: Answers & Source Documents")
    .setHelpText("Help us understand where the answers to employee questions live today.");

  form.addCheckboxItem()
    .setTitle("Where do you typically find answers to employee queries? (Select all that apply)")
    .setRequired(true)
    .setChoiceValues([
      "Employee handbook / HR policy documents",
      "HRIS system",
      "Internal wiki / Confluence / Notion",
      "Email threads / past responses",
      "Ask a senior HR colleague",
      "Payroll system",
      "Government / statutory websites",
      "I compose answers from memory / experience",
      "Other"
    ]);

  form.addParagraphTextItem()
    .setTitle("Are there specific documents or resources you wish the chatbot could reference?")
    .setHelpText(
      "e.g., 'Leave Policy 2025 PDF', 'Benefits FAQ on Notion', 'Tax Declaration Guide'"
    );

  // ═══════════════════════════════════════════════════════════════════
  // Section 8: Pain Points & Prioritisation
  // ═══════════════════════════════════════════════════════════════════

  form.addSectionHeaderItem()
    .setTitle("Section 8: Pain Points & Prioritisation")
    .setHelpText("Help us decide what to build first.");

  form.addParagraphTextItem()
    .setTitle("What is the most time-consuming part of answering repetitive queries?")
    .setRequired(true);

  form.addParagraphTextItem()
    .setTitle("Which manual workflow wastes the most HR team time today?")
    .setRequired(true)
    .setHelpText(
      "e.g., 'Processing leave requests that come via email instead of the portal', " +
      "'Manually generating experience letters for every exit', etc."
    );

  form.addParagraphTextItem()
    .setTitle("Are there queries where employees frequently misunderstand or need follow-up clarification?")
    .setHelpText("These are great candidates for the chatbot to handle with clear, step-by-step guidance.");

  form.addListItem()
    .setTitle("If the chatbot could do only ONE thing, what should it be?")
    .setRequired(true)
    .setChoiceValues([
      "Answer policy questions instantly",
      "Handle leave applications end-to-end",
      "Process claims and reimbursements",
      "Generate letters and documents on demand",
      "Automate onboarding for new joiners",
      "Guide employees through offboarding/exit",
      "Provide payslip and tax info on request",
      "Send proactive reminders and notifications"
    ]);

  form.addParagraphTextItem()
    .setTitle("Any other suggestions or comments?");

  // ═══════════════════════════════════════════════════════════════════
  // Link responses to a Google Sheet & log URLs
  // ═══════════════════════════════════════════════════════════════════

  var ss = SpreadsheetApp.create("HR Survey Responses — " + new Date().toISOString().slice(0, 10));
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());

  Logger.log("Form created successfully!");
  Logger.log("Edit URL     : " + form.getEditUrl());
  Logger.log("Share URL    : " + form.getPublishedUrl());
  Logger.log("Responses in : " + ss.getUrl());

  // Send yourself a quick email with the links
  var email = Session.getActiveUser().getEmail();
  if (email) {
    MailApp.sendEmail(
      email,
      "HR Survey Form Created",
      "Your HR Query & Workflow Automation Survey is ready!\n\n" +
        "Edit:  " + form.getEditUrl() + "\n" +
        "Share: " + form.getPublishedUrl() + "\n" +
        "Responses spreadsheet: " + ss.getUrl()
    );
  }
}
