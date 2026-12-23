const { PAYMENT_STATUS } = require('../models/paymentModel');

const UNKNOWN_STUDENT = 'Unknown';

class ReportService {
  constructor({ courses }) {
    this.courses = courses;
  }

  async financialReport() {
    const rows = await this.courses.listWithEnrollments();
    const reportByCourse = new Map();

    for (const row of rows) {
      if (!reportByCourse.has(row.courseId)) {
        reportByCourse.set(row.courseId, { course: row.courseTitle, revenue: 0, students: [] });
      }
      if (row.enrollmentId === null) continue;

      const courseReport = reportByCourse.get(row.courseId);
      if (row.paymentStatus === PAYMENT_STATUS.PAID) courseReport.revenue += row.amount;
      courseReport.students.push({
        student: row.studentName ?? UNKNOWN_STUDENT,
        paid: row.amount ?? 0,
      });
    }

    return [...reportByCourse.values()];
  }
}

module.exports = ReportService;
