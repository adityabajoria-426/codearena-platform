-- Corrected PostgreSQL SQL DML / query file synced with corrected DDL and dummy data

-- Q1 FIND DEVELOPERS WHO HAVE NOT PARTICIPATED IN ANY CONTEST OR ASSIGNMENT.
SELECT d.*
FROM developer d
WHERE NOT EXISTS (SELECT 1 FROM participate p WHERE p.dev_id = d.dev_id)
   OR NOT EXISTS (SELECT 1 FROM practice_assignment pa WHERE pa.dev_id = d.dev_id);

-- Q2 FIND DEVELOPERS WHO HAVE NOT PARTICIPATED IN CONTEST BUT HAVE PARTICIPATED IN ASSIGNMENT.
SELECT d.*
FROM developer d
WHERE NOT EXISTS (SELECT 1 FROM participate p WHERE p.dev_id = d.dev_id)
  AND EXISTS (SELECT 1 FROM practice_assignment pa WHERE pa.dev_id = d.dev_id);

-- Q3 FIND THE QUESTION THAT HAS THE MAXIMUM NUMBER OF TEST CASES.
SELECT q.*, tc.testcase_count
FROM question q
JOIN (
    SELECT que_id, COUNT(*) AS testcase_count
    FROM testcase
    GROUP BY que_id
    ORDER BY testcase_count DESC, que_id
    LIMIT 1
) tc ON tc.que_id = q.que_id;

-- Q4 FIND JAVA DEVELOPERS AGE > 20 WHO TOOK PART IN A CONTEST ORGANIZED BY BlueOrbit Tech.
SELECT DISTINCT d.*
FROM developer d
JOIN contains c ON c.dev_id = d.dev_id
JOIN skill s ON s.skill_id = c.skill_id
JOIN participate p ON p.dev_id = d.dev_id
JOIN contest ct ON ct.con_id = p.con_id
JOIN company co ON co.com_id = ct.com_id
WHERE s.s_name = 'JAVA'
  AND age(current_date, d.dob) > interval '20 years'
  AND co.c_name = 'BlueOrbit Tech';

-- Q5 LIST ASSIGNMENT DETAILS CREATED BY ADMINS WHOSE NAME STARTS WITH H OR P.
SELECT a.*, ad.a_name
FROM assignment a
JOIN admin ad ON ad.adm_id = a.adm_id
WHERE upper(ad.a_name) SIMILAR TO '(P|H)%';

-- Q6 FIND DEVELOPERS RECRUITED IN CONTEST 'BlueOrbit Hiring Challenge'.
SELECT d.*
FROM developer d
JOIN participate p ON p.dev_id = d.dev_id
JOIN contest c ON c.con_id = p.con_id
WHERE c.c_name = 'BlueOrbit Hiring Challenge'
  AND p.is_recruited = TRUE;

-- Q7 FIND DEVELOPERS AND THEIR JOB TITLES WHO WERE EVER RECRUITED.
SELECT ji.job_title, d.*
FROM developer d
JOIN participate p ON p.dev_id = d.dev_id
JOIN job_information ji ON ji.con_id = p.con_id
WHERE p.is_recruited = TRUE;

-- Q8 FIND DEVELOPERS WHO WERE RECRUITED AT LEAST 2 TIMES.
SELECT d.*
FROM developer d
JOIN (
    SELECT dev_id
    FROM participate
    WHERE is_recruited = TRUE
    GROUP BY dev_id
    HAVING COUNT(*) >= 2
) x ON x.dev_id = d.dev_id;

-- Q9 FIND DEVELOPERS WHO GOT THE HIGHEST OFFER.
SELECT d.*, ji.salary
FROM developer d
JOIN participate p ON p.dev_id = d.dev_id
JOIN job_information ji ON ji.con_id = p.con_id
WHERE p.is_recruited = TRUE
  AND ji.salary = (SELECT MAX(salary) FROM job_information);

-- Q10 FIND THE SKILL MOST ACQUIRED BY DEVELOPERS.
SELECT s.*, x.dev_count
FROM skill s
JOIN (
    SELECT skill_id, COUNT(*) AS dev_count
    FROM contains
    GROUP BY skill_id
    ORDER BY dev_count DESC, skill_id
    LIMIT 1
) x ON x.skill_id = s.skill_id;

-- Q11 FIND DEVELOPER IDS WHO PARTICIPATED IN ALL CONTESTS ORGANIZED BY BlueOrbit Tech.
SELECT p.dev_id
FROM participate p
GROUP BY p.dev_id
HAVING COUNT(DISTINCT CASE
    WHEN p.con_id IN (
        SELECT ct.con_id
        FROM contest ct
        JOIN company co ON co.com_id = ct.com_id
        WHERE co.c_name = 'BlueOrbit Tech'
    ) THEN p.con_id
END) = (
    SELECT COUNT(*)
    FROM contest ct
    JOIN company co ON co.com_id = ct.com_id
    WHERE co.c_name = 'BlueOrbit Tech'
);

-- Q12 FIND DEVELOPERS WHO ACQUIRED ALL SKILLS.
SELECT d.dev_id
FROM developer d
WHERE NOT EXISTS (
    SELECT 1
    FROM skill s
    WHERE NOT EXISTS (
        SELECT 1
        FROM contains c
        WHERE c.dev_id = d.dev_id
          AND c.skill_id = s.skill_id
    )
);

-- Q13 FIND DEVELOPERS WHO HAVE PARTICIPATED IN ALL ASSIGNMENTS.
SELECT d.dev_id
FROM developer d
WHERE NOT EXISTS (
    SELECT 1
    FROM assignment a
    WHERE NOT EXISTS (
        SELECT 1
        FROM practice_assignment pa
        WHERE pa.dev_id = d.dev_id
          AND pa.assi_id = a.assi_id
    )
);

-- Q14 FIND THE TOP 10 DEVELOPERS WHO ATTENDED THE MAXIMUM NUMBER OF CONTESTS.
SELECT dev_id, COUNT(con_id) AS num
FROM participate
GROUP BY dev_id
ORDER BY num DESC, dev_id
LIMIT 10;

-- Q15 FIND DEVELOPERS WHO WERE OFFERED SALARY MORE THAN OR EQUAL TO AVG RECRUITED SALARY.
SELECT DISTINCT d.*
FROM developer d
JOIN participate p ON p.dev_id = d.dev_id
JOIN job_information ji ON ji.con_id = p.con_id
WHERE p.is_recruited = TRUE
  AND ji.salary >= (
      SELECT AVG(ji2.salary)
      FROM job_information ji2
      JOIN participate p2 ON p2.con_id = ji2.con_id
      WHERE p2.is_recruited = TRUE
  );

-- Q16 SELECT TOP 5 DEVELOPERS BASED ON PROFILE SCORE.
SELECT d.*, p.total_score
FROM developer d
JOIN profile p ON p.dev_id = d.dev_id
ORDER BY p.total_score DESC, d.dev_id
LIMIT 5;

-- Q17 FIND THE NAME OF THE DEVELOPER WHO ATTENDED THE HIGHEST NUMBER OF ASSIGNMENTS.
SELECT d.d_name
FROM developer d
JOIN (
    SELECT dev_id, COUNT(assi_id) AS num
    FROM practice_assignment
    GROUP BY dev_id
    ORDER BY num DESC, dev_id
    LIMIT 1
) x ON x.dev_id = d.dev_id;

-- Q18 FIND THE MOST DIFFICULT QUESTION BASED ON UNSOLVED / INCOMPLETE ATTEMPTS.
SELECT q.que_id, q.title, COUNT(*) AS unresolved_count
FROM (
    SELECT que_id
    FROM attend_que_assignment
    WHERE status = 'UNSOLVED'
    UNION ALL
    SELECT que_id
    FROM attend_que_contest
    WHERE status = 'INCOMPLETE'
) x
JOIN question q ON q.que_id = x.que_id
GROUP BY q.que_id, q.title
ORDER BY unresolved_count DESC, q.que_id
LIMIT 1;

-- Q19 FIND DEVELOPERS WHO GOT AT LEAST ONE CERTIFICATE.
SELECT dev_id, COUNT(*) AS certificate_count
FROM certificate
GROUP BY dev_id
HAVING COUNT(*) >= 1;

-- Q20 FIND THE COMPANY THAT RECRUITED THE MAXIMUM NUMBER OF DEVELOPERS.
SELECT co.com_id, co.c_name, COUNT(*) AS recruited_count
FROM participate p
JOIN contest ct ON ct.con_id = p.con_id
JOIN company co ON co.com_id = ct.com_id
WHERE p.is_recruited = TRUE
GROUP BY co.com_id, co.c_name
ORDER BY recruited_count DESC, co.com_id
LIMIT 1;

-- Q21 LIST DEVELOPERS WHOSE CURRENT_EDUCATION IS 'MSCIT'.
SELECT d.d_name
FROM developer d
JOIN profile p ON p.dev_id = d.dev_id
WHERE p.current_education = 'MSCIT';

-- Q22 LIST NAMES OF DEVELOPERS WHO ATTENDED A TEST CASE WHOSE OUTPUT IS 'Output3'.
SELECT DISTINCT d.d_name
FROM developer d
JOIN attend_testcase_assignment ata ON ata.dev_id = d.dev_id
JOIN testcase t ON t.input = ata.input AND t.que_id = ata.que_id
WHERE t.output = 'Output3';

-- Q23 COUNT THE NUMBER OF ATTEMPTS BY THE DEVELOPER WHO ATTEMPTED THE MAXIMUM NUMBER OF QUESTIONS.
SELECT dev_id, COUNT(*) AS attempt_count
FROM attend_que_assignment
GROUP BY dev_id
ORDER BY attempt_count DESC, dev_id
LIMIT 1;

-- Q24 NAME OF DEVELOPER WHO GOT THE MAXIMUM SCORE IN ANY QUESTION THEY ARE MAPPED TO BY SKILL.
SELECT d.d_name, MAX(q.total_score) AS max_total_score
FROM developer d
JOIN contains c ON c.dev_id = d.dev_id
JOIN question q ON q.skill_id = c.skill_id
GROUP BY d.d_name
ORDER BY max_total_score DESC, d.d_name
LIMIT 1;

-- Q25 NAME OF THE DEVELOPER WHO ATTEMPTED A QUESTION WITH DIFFICULTY MODERATE AND TITLE 'OOP Concept'.
SELECT DISTINCT d.d_name, q.difficulty_level
FROM developer d
JOIN attend_que_assignment aqa ON aqa.dev_id = d.dev_id
JOIN question q ON q.que_id = aqa.que_id
WHERE q.difficulty_level = 'MODERATE'
  AND q.title = 'OOP Concept';

-- Q26 TOP 5 DEVELOPERS WITH MAXIMUM SCORE FROM INDIA.
SELECT d.d_name, p.total_score
FROM developer d
JOIN profile p ON p.dev_id = d.dev_id
WHERE d.d_country = 'INDIA'
ORDER BY p.total_score DESC, d.d_name
LIMIT 5;

-- Q27 LIST DEVELOPER DETAILS WHO HAVE TRAVELING AS A HOBBY AND HAVE AT LEAST 1000 POINTS.
SELECT d.*, p.total_score, h.h_name
FROM developer d
JOIN hobby h ON h.dev_id = d.dev_id
JOIN profile p ON p.dev_id = d.dev_id
WHERE lower(h.h_name) = 'traveling'
  AND p.total_score > 1000;

-- Q28 LIST DEVELOPERS RECRUITED BY BlueOrbit Tech AFTER 2018.
SELECT DISTINCT d.*
FROM developer d
JOIN participate p ON p.dev_id = d.dev_id
JOIN contest ct ON ct.con_id = p.con_id
JOIN company co ON co.com_id = ct.com_id
WHERE co.c_name = 'BlueOrbit Tech'
  AND p.pr_create_at >= TIMESTAMPTZ '2018-01-01 00:00:00+05:30'
  AND p.is_recruited = TRUE;

-- Q29 LIST THE BEST PERFORMER IN CONTEST CON0000003.
SELECT *
FROM participate
WHERE con_id = 'CON0000003'
ORDER BY score DESC, dev_id
LIMIT 1;

-- Q30 LIST THE CONTEST THAT HAD THE MAXIMUM TIME DURATION.
SELECT *
FROM contest
WHERE (end_time_date - start_time_date) = (
    SELECT MAX(end_time_date - start_time_date)
    FROM contest
);

-- Q31 LIST DEVELOPERS WHO ARE FROM BCA AND GOT RECRUITED BY ANY COMPANY.
SELECT DISTINCT d.d_name
FROM developer d
JOIN profile p ON p.dev_id = d.dev_id
JOIN participate pa ON pa.dev_id = d.dev_id
WHERE p.qualification = 'BCA'
  AND pa.is_recruited = TRUE;

-- Q32 LIST THE NON-IT COMPANIES THAT PROVIDE PACKAGE ABOVE 9 LAKH.
SELECT DISTINCT c.c_name, c.company_type
FROM company c
JOIN contest ct ON ct.com_id = c.com_id
JOIN job_information ji ON ji.con_id = ct.con_id
WHERE c.company_type = 'NON-IT'
  AND ji.salary > 900000;

-- Q33 LIST DEVELOPERS RECRUITED AS 'Backend Developer' AND ALSO HAVING SKILL C++ OR JAVA.
SELECT DISTINCT d.d_name
FROM developer d
JOIN contains c ON c.dev_id = d.dev_id
JOIN skill s ON s.skill_id = c.skill_id
JOIN participate p ON p.dev_id = d.dev_id
JOIN job_information ji ON ji.con_id = p.con_id
WHERE p.is_recruited = TRUE
  AND ji.job_title = 'Backend Developer'
  AND s.s_name IN ('C++', 'JAVA');

-- Q34 TOP 3 DEVELOPERS WHO GOT MAXIMUM CERTIFICATES IN 2025.
SELECT d.d_name, COUNT(*) AS certificate_count
FROM developer d
JOIN certificate c ON c.dev_id = d.dev_id
JOIN contest ct ON ct.con_id = c.con_id
WHERE EXTRACT(YEAR FROM ct.start_time_date) = 2025
GROUP BY d.d_name
ORDER BY certificate_count DESC, d.d_name
LIMIT 3;

-- Q35 LIST CONTESTS ORGANIZED BY ADMINS.
SELECT ct.*, ad.a_name
FROM contest ct
JOIN admin ad ON ad.adm_id = ct.adm_id;

-- Q36 LIST CONTESTS ORGANIZED BY COMPANIES.
SELECT ct.*, co.c_name AS company_name
FROM contest ct
JOIN company co ON co.com_id = ct.com_id;

-- Q37 LIST QUESTIONS ASSIGNED TO EACH ASSIGNMENT.
SELECT qa.assi_id, qa.que_id, q.title
FROM que_assign_assignment qa
JOIN question q ON q.que_id = qa.que_id
ORDER BY qa.assi_id, qa.que_id;

-- Q38 LIST QUESTIONS INCLUDED IN EACH CONTEST.
SELECT ai.con_id, ai.que_id, q.title
FROM assign_in ai
JOIN question q ON q.que_id = ai.que_id
ORDER BY ai.con_id, ai.que_id;

-- Q39 FIND DEVELOPERS WHO HAVE BOTH CONTEST AND ASSIGNMENT ACTIVITY.
SELECT d.*
FROM developer d
WHERE EXISTS (SELECT 1 FROM participate p WHERE p.dev_id = d.dev_id)
  AND EXISTS (SELECT 1 FROM practice_assignment pa WHERE pa.dev_id = d.dev_id);

-- Q40 LIST DEVELOPERS WITH THEIR TOTAL SKILL SCORE.
SELECT d.dev_id, d.d_name, COALESCE(SUM(c.score), 0) AS skill_score
FROM developer d
LEFT JOIN contains c ON c.dev_id = d.dev_id
GROUP BY d.dev_id, d.d_name
ORDER BY skill_score DESC, d.dev_id;

-- Q41 FIND QUESTIONS NEVER ATTEMPTED IN ASSIGNMENTS.
SELECT q.*
FROM question q
WHERE NOT EXISTS (
    SELECT 1
    FROM attend_que_assignment aqa
    WHERE aqa.que_id = q.que_id
);

-- Q42 FIND QUESTIONS NEVER ATTEMPTED IN CONTESTS.
SELECT q.*
FROM question q
WHERE NOT EXISTS (
    SELECT 1
    FROM attend_que_contest aqc
    WHERE aqc.que_id = q.que_id
);

-- Q43 LIST DEVELOPERS WITH CERTIFICATES AND RANKS.
SELECT d.d_name, c.title, c.rank
FROM certificate c
JOIN developer d ON d.dev_id = c.dev_id
ORDER BY c.title, c.rank;

-- Q44 LIST TOP 10 DIFFICULT TEST CASES BASED ON FAILED ATTEMPTS.
SELECT t.que_id, t.input, COUNT(*) AS total_fail
FROM testcase t
JOIN (
    SELECT que_id, input
    FROM attend_testcase_contest
    WHERE status = 'FAIL'
    UNION ALL
    SELECT que_id, input
    FROM attend_testcase_assignment
    WHERE status = 'FAIL'
) f ON f.que_id = t.que_id AND f.input = t.input
GROUP BY t.que_id, t.input
ORDER BY total_fail DESC, t.que_id, t.input
LIMIT 10;

-- Q45 LIST QUESID OF TOP 3 MOST SOLVED QUESTIONS FOR SKILL SKI0001.
SELECT q.que_id, COUNT(*) AS solved_count, q.skill_id
FROM question q
JOIN (
    SELECT que_id
    FROM attend_que_assignment
    WHERE status = 'SOLVED'
    UNION ALL
    SELECT que_id
    FROM attend_que_contest
    WHERE status = 'COMPLETE'
) r ON r.que_id = q.que_id
WHERE q.skill_id = 'SKI0001'
GROUP BY q.que_id, q.skill_id
ORDER BY solved_count DESC, q.que_id
LIMIT 3;
