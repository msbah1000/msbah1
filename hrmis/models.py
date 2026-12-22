"""Module: models.
"""
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Grade(models.Model):
    """Grade."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=120)
    minimum_salary = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    maximum_salary = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    active = models.BooleanField(default=True)

    def clean(self):
        """clean."""
        if self.maximum_salary and self.maximum_salary < self.minimum_salary:
            raise ValidationError("Maximum salary cannot be below minimum salary.")

    def __str__(self):
        """str."""
        return f"{self.code} - {self.name}"

class EstablishmentPost(models.Model):
    """EstablishmentPost."""
    STATUS = [("vacant","Vacant"),("filled","Filled"),("frozen","Frozen"),("abolished","Abolished")]
    reference = models.CharField(max_length=60, unique=True)
    organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="hrmis_establishment_posts")
    job_title = models.CharField(max_length=180)
    grade = models.ForeignKey(Grade, on_delete=models.PROTECT, related_name="posts")
    approved_positions = models.PositiveIntegerField(default=1)
    filled_positions = models.PositiveIntegerField(default=0)
    budget_line = models.ForeignKey("budget.BudgetLine", on_delete=models.PROTECT, null=True, blank=True, related_name="hrmis_establishment_posts")
    status = models.CharField(max_length=20, choices=STATUS, default="vacant")
    effective_date = models.DateField()
    notes = models.TextField(blank=True)

    @property
    def vacancies(self):
        """vacancies."""
        return max(self.approved_positions - self.filled_positions, 0)

    def clean(self):
        """clean."""
        if self.filled_positions > self.approved_positions:
            raise ValidationError("Filled positions cannot exceed approved positions.")

    def __str__(self):
        """str."""
        return f"{self.reference} - {self.job_title}"

class PersonnelProfile(models.Model):
    """PersonnelProfile."""
    STATUS = [("active","Active"),("on_leave","On Leave"),("suspended","Suspended"),("seconded","Seconded"),("separated","Separated")]
    employee = models.OneToOneField("payroll.Employee", on_delete=models.PROTECT, related_name="hr_profile")
    post = models.ForeignKey(EstablishmentPost, on_delete=models.PROTECT, related_name="personnel")
    appointment_date = models.DateField()
    confirmation_date = models.DateField(null=True, blank=True)
    retirement_date = models.DateField(null=True, blank=True)
    employment_type = models.CharField(max_length=30, choices=[
        ("permanent","Permanent"),("contract","Contract"),("temporary","Temporary"),("secondment","Secondment")
    ], default="permanent")
    status = models.CharField(max_length=20, choices=STATUS, default="active")
    supervisor_name = models.CharField(max_length=180, blank=True)
    work_location = models.CharField(max_length=180, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, blank=True)
    national_id = models.CharField(max_length=100, blank=True)
    official_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    emergency_contact_name = models.CharField(max_length=180, blank=True)
    emergency_contact_phone = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class RecruitmentRequest(models.Model):
    """RecruitmentRequest."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("approved","Approved"),("advertised","Advertised"),("filled","Filled"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=60, unique=True)
    post = models.ForeignKey(EstablishmentPost, on_delete=models.PROTECT, related_name="recruitment_requests")
    positions_requested = models.PositiveIntegerField(default=1)
    justification = models.TextField()
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recruitment_requests")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="recruitment_requests_approved")
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.positions_requested > self.post.vacancies:
            raise ValidationError("Recruitment request exceeds available establishment vacancies.")

class JobApplication(models.Model):
    """JobApplication."""
    STATUS = [("received","Received"),("shortlisted","Shortlisted"),("interviewed","Interviewed"),("selected","Selected"),("rejected","Rejected"),("withdrawn","Withdrawn")]
    reference = models.CharField(max_length=60, unique=True)
    recruitment = models.ForeignKey(RecruitmentRequest, on_delete=models.CASCADE, related_name="applications")
    applicant_name = models.CharField(max_length=200)
    national_id = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    qualification_summary = models.TextField(blank=True)
    score = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="received")

class LeaveType(models.Model):
    """LeaveType."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=120)
    annual_entitlement_days = models.PositiveIntegerField(default=0)
    paid = models.BooleanField(default=True)
    requires_attachment = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    def __str__(self):
        """str."""
        return self.name

class LeaveRequest(models.Model):
    """LeaveRequest."""
    STATUS = [("draft","Draft"),("submitted","Submitted"),("approved","Approved"),("rejected","Rejected"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=60, unique=True)
    employee = models.ForeignKey("payroll.Employee", on_delete=models.PROTECT, related_name="leave_requests")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="requests")
    start_date = models.DateField()
    end_date = models.DateField()
    days_requested = models.PositiveIntegerField()
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="leave_requests_made")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="leave_requests_approved")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean."""
        if self.end_date < self.start_date:
            raise ValidationError("Leave end date cannot be before start date.")

class LeaveBalance(models.Model):
    """LeaveBalance."""
    employee = models.ForeignKey("payroll.Employee", on_delete=models.CASCADE, related_name="leave_balances")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT)
    year = models.PositiveIntegerField()
    entitlement = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    used = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    adjustment = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta:
        """Meta."""
        unique_together = ("employee","leave_type","year")

    @property
    def available(self):
        """available."""
        return self.entitlement + self.adjustment - self.used

class PersonnelAction(models.Model):
    """PersonnelAction."""
    TYPES = [("promotion","Promotion"),("transfer","Transfer"),("secondment","Secondment"),("salary_change","Salary Change"),("acting","Acting Appointment"),("confirmation","Confirmation")]
    STATUS = [("draft","Draft"),("approved","Approved"),("implemented","Implemented"),("cancelled","Cancelled")]
    reference = models.CharField(max_length=60, unique=True)
    employee = models.ForeignKey("payroll.Employee", on_delete=models.PROTECT, related_name="personnel_actions")
    action_type = models.CharField(max_length=30, choices=TYPES)
    effective_date = models.DateField()
    from_organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="personnel_actions_from")
    to_organization = models.ForeignKey("organizations.OrganizationUnit", on_delete=models.PROTECT, related_name="personnel_actions_to")
    from_grade = models.ForeignKey(Grade, on_delete=models.PROTECT, null=True, blank=True, related_name="actions_from")
    to_grade = models.ForeignKey(Grade, on_delete=models.PROTECT, null=True, blank=True, related_name="actions_to")
    new_basic_salary = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)

class DisciplinaryCase(models.Model):
    """DisciplinaryCase."""
    STATUS = [("open","Open"),("investigating","Investigating"),("hearing","Hearing"),("decided","Decided"),("appealed","Appealed"),("closed","Closed")]
    reference = models.CharField(max_length=60, unique=True)
    employee = models.ForeignKey("payroll.Employee", on_delete=models.PROTECT, related_name="disciplinary_cases")
    opened_date = models.DateField()
    allegation = models.TextField()
    findings = models.TextField(blank=True)
    decision = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="open")
    confidential = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

class TrainingRecord(models.Model):
    """TrainingRecord."""
    reference = models.CharField(max_length=60, unique=True)
    employee = models.ForeignKey("payroll.Employee", on_delete=models.PROTECT, related_name="training_records")
    course_title = models.CharField(max_length=220)
    provider = models.CharField(max_length=180, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    cost = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    sponsored = models.BooleanField(default=False)
    outcome = models.CharField(max_length=180, blank=True)

class Separation(models.Model):
    """Separation."""
    TYPES = [("retirement","Retirement"),("resignation","Resignation"),("termination","Termination"),("dismissal","Dismissal"),("death","Death"),("end_contract","End of Contract")]
    reference = models.CharField(max_length=60, unique=True)
    employee = models.OneToOneField("payroll.Employee", on_delete=models.PROTECT, related_name="separation")
    separation_type = models.CharField(max_length=30, choices=TYPES)
    effective_date = models.DateField()
    reason = models.TextField(blank=True)
    terminal_benefit = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)



class JobTitle(models.Model):
    """JobTitle."""
    code = models.CharField(max_length=40, unique=True)
    title = models.CharField(max_length=180)
    job_family = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    minimum_qualification = models.TextField(blank=True)
    active = models.BooleanField(default=True)
    def __str__(self):
        """str."""
        return f"{self.code} - {self.title}"

class EmployeeDocument(models.Model):
    """EmployeeDocument."""
    TYPES=[('appointment','Appointment Letter'),('contract','Employment Contract'),('id','Identification'),('certificate','Certificate'),('performance','Performance Record'),('disciplinary','Disciplinary Record'),('other','Other')]
    employee=models.ForeignKey(PersonnelProfile,on_delete=models.CASCADE,related_name='documents')
    document_type=models.CharField(max_length=30,choices=TYPES)
    title=models.CharField(max_length=180)
    reference=models.CharField(max_length=120,blank=True)
    issue_date=models.DateField(null=True,blank=True)
    expiry_date=models.DateField(null=True,blank=True)
    file=models.FileField(upload_to='hrmis/employee_documents/',null=True,blank=True)
    confidential=models.BooleanField(default=False)
    uploaded_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    uploaded_at=models.DateTimeField(auto_now_add=True)

class Dependant(models.Model):
    """Dependant."""
    employee=models.ForeignKey(PersonnelProfile,on_delete=models.CASCADE,related_name='dependants')
    name=models.CharField(max_length=180)
    relationship=models.CharField(max_length=80)
    date_of_birth=models.DateField(null=True,blank=True)
    beneficiary_percentage=models.DecimalField(max_digits=5,decimal_places=2,default=0)
    def clean(self):
        """clean."""
        if self.beneficiary_percentage < 0 or self.beneficiary_percentage > 100:
            raise ValidationError('Beneficiary percentage must be between 0 and 100.')

class EmployeeBankDetail(models.Model):
    """EmployeeBankDetail."""
    employee=models.OneToOneField(PersonnelProfile,on_delete=models.CASCADE,related_name='bank_detail')
    bank_name=models.CharField(max_length=180)
    branch=models.CharField(max_length=120,blank=True)
    account_name=models.CharField(max_length=180)
    account_number=models.CharField(max_length=120)
    verified=models.BooleanField(default=False)
    verified_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True)
    verified_at=models.DateTimeField(null=True,blank=True)

class OnboardingChecklist(models.Model):
    """OnboardingChecklist."""
    employee=models.OneToOneField(PersonnelProfile,on_delete=models.CASCADE,related_name='onboarding')
    appointment_letter_issued=models.BooleanField(default=False)
    payroll_registered=models.BooleanField(default=False)
    pension_registered=models.BooleanField(default=False)
    bank_verified=models.BooleanField(default=False)
    id_card_issued=models.BooleanField(default=False)
    induction_completed=models.BooleanField(default=False)
    assets_assigned=models.BooleanField(default=False)
    completed=models.BooleanField(default=False)

class AttendanceRecord(models.Model):
    """AttendanceRecord."""
    employee=models.ForeignKey('payroll.Employee',on_delete=models.CASCADE,related_name='hr_attendance_records')
    attendance_date=models.DateField()
    check_in=models.TimeField(null=True,blank=True)
    check_out=models.TimeField(null=True,blank=True)
    status=models.CharField(max_length=20,choices=[('present','Present'),('absent','Absent'),('late','Late'),('leave','On Leave'),('official_duty','Official Duty')],default='present')
    source=models.CharField(max_length=30,choices=[('manual','Manual'),('biometric','Biometric'),('import','Import')],default='manual')
    notes=models.CharField(max_length=220,blank=True)
    class Meta:
        """Meta."""
        unique_together=('employee','attendance_date')

class Timesheet(models.Model):
    """Timesheet."""
    STATUS=[('draft','Draft'),('submitted','Submitted'),('approved','Approved'),('rejected','Rejected')]
    employee=models.ForeignKey('payroll.Employee',on_delete=models.CASCADE,related_name='hr_timesheets')
    week_start=models.DateField()
    regular_hours=models.DecimalField(max_digits=7,decimal_places=2,default=0)
    overtime_hours=models.DecimalField(max_digits=7,decimal_places=2,default=0)
    status=models.CharField(max_length=20,choices=STATUS,default='draft')
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True)

class PerformanceCycle(models.Model):
    """PerformanceCycle."""
    organization=models.ForeignKey('organizations.OrganizationUnit',on_delete=models.PROTECT,related_name='hr_performance_cycles')
    name=models.CharField(max_length=180)
    year=models.PositiveIntegerField()
    start_date=models.DateField()
    end_date=models.DateField()
    active=models.BooleanField(default=True)
    class Meta:
        """Meta."""
        unique_together=('organization','name','year')
    def __str__(self):
        """str."""
        return f"{self.name} {self.year}"

class PerformanceAppraisal(models.Model):
    """PerformanceAppraisal."""
    STATUS=[('draft','Draft'),('employee_submitted','Employee Submitted'),('manager_reviewed','Manager Reviewed'),('moderated','Moderated'),('final','Final')]
    reference=models.CharField(max_length=60,unique=True)
    cycle=models.ForeignKey(PerformanceCycle,on_delete=models.PROTECT,related_name='appraisals')
    employee=models.ForeignKey('payroll.Employee',on_delete=models.PROTECT,related_name='hr_appraisals')
    manager=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='hr_appraisals_managed')
    objectives_score=models.DecimalField(max_digits=5,decimal_places=2,default=0)
    competency_score=models.DecimalField(max_digits=5,decimal_places=2,default=0)
    overall_score=models.DecimalField(max_digits=5,decimal_places=2,default=0)
    employee_comments=models.TextField(blank=True)
    manager_comments=models.TextField(blank=True)
    status=models.CharField(max_length=30,choices=STATUS,default='draft')
    def calculate_overall(self):
        """calculate overall."""
        self.overall_score=(self.objectives_score+self.competency_score)/Decimal('2')
        return self.overall_score

class PerformanceObjective(models.Model):
    """PerformanceObjective."""
    appraisal=models.ForeignKey(PerformanceAppraisal,on_delete=models.CASCADE,related_name='objectives')
    description=models.TextField()
    weight=models.DecimalField(max_digits=5,decimal_places=2,default=0)
    target=models.CharField(max_length=220,blank=True)
    achievement=models.CharField(max_length=220,blank=True)
    score=models.DecimalField(max_digits=5,decimal_places=2,default=0)

class TrainingCourse(models.Model):
    """TrainingCourse."""
    code=models.CharField(max_length=60,unique=True)
    title=models.CharField(max_length=220)
    provider=models.CharField(max_length=180,blank=True)
    category=models.CharField(max_length=120,blank=True)
    mandatory=models.BooleanField(default=False)
    active=models.BooleanField(default=True)
    def __str__(self):
        """str."""
        return f"{self.code} - {self.title}"

class TrainingNomination(models.Model):
    """TrainingNomination."""
    STATUS=[('nominated','Nominated'),('approved','Approved'),('completed','Completed'),('cancelled','Cancelled')]
    reference=models.CharField(max_length=60,unique=True)
    employee=models.ForeignKey('payroll.Employee',on_delete=models.PROTECT,related_name='hr_training_nominations')
    course=models.ForeignKey(TrainingCourse,on_delete=models.PROTECT,related_name='nominations')
    start_date=models.DateField()
    end_date=models.DateField()
    cost=models.DecimalField(max_digits=18,decimal_places=2,default=0)
    funding_source=models.CharField(max_length=180,blank=True)
    outcome=models.CharField(max_length=180,blank=True)
    status=models.CharField(max_length=20,choices=STATUS,default='nominated')
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True)

class Grievance(models.Model):
    """Grievance."""
    STATUS=[('open','Open'),('under_review','Under Review'),('resolved','Resolved'),('closed','Closed')]
    reference=models.CharField(max_length=60,unique=True)
    employee=models.ForeignKey('payroll.Employee',on_delete=models.PROTECT,related_name='hr_grievances')
    submitted_date=models.DateField()
    subject=models.CharField(max_length=200)
    details=models.TextField()
    resolution=models.TextField(blank=True)
    status=models.CharField(max_length=20,choices=STATUS,default='open')

class SuccessionPlan(models.Model):
    """SuccessionPlan."""
    post=models.ForeignKey(EstablishmentPost,on_delete=models.PROTECT,related_name='succession_plans')
    candidate=models.ForeignKey('payroll.Employee',on_delete=models.PROTECT,related_name='succession_nominations')
    readiness=models.CharField(max_length=30,choices=[('ready_now','Ready Now'),('1_2_years','Ready in 1-2 Years'),('3_5_years','Ready in 3-5 Years')])
    development_actions=models.TextField(blank=True)
    active=models.BooleanField(default=True)

class HRCaseNote(models.Model):
    """HRCaseNote."""
    employee=models.ForeignKey('payroll.Employee',on_delete=models.CASCADE,related_name='hr_case_notes')
    note_date=models.DateField()
    category=models.CharField(max_length=80)
    note=models.TextField()
    confidential=models.BooleanField(default=True)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
