-- PostgreSQL dummy DML / insert script synced with corrected DDL

INSERT INTO DEVELOPER
(DEV_ID, D_NAME, D_EMAIL, D_CONTACT_INFO, D_ADDRESS, D_COUNTRY, GENDER, DOB)
VALUES
('DEV0001','Aarav Shah','aarav.shah@dummy.dev',9100000001,'Riverfront Road, Ahmedabad','INDIA','M','2000-01-15'),
('DEV0002','Mira Patel','mira.patel@dummy.dev',9100000002,'Satellite, Ahmedabad','INDIA','F','2001-03-22'),
('DEV0003','Kabir Rao','kabir.rao@dummy.dev',9100000003,'Andheri West, Mumbai','INDIA','M','1999-07-11'),
('DEV0004','Isha Nair','isha.nair@dummy.dev',9100000004,'Indiranagar, Bengaluru','INDIA','F','2000-11-05'),
('DEV0005','Vihaan Sen','vihaan.sen@dummy.dev',9100000005,'Gachibowli, Hyderabad','INDIA','M','2002-05-30');

INSERT INTO COMPANY
(COM_ID, C_NAME, C_EMAIL, C_CONTACT_INFO, C_ADDRESS, C_COUNTRY, COMPANY_TYPE, COMPANY_SIZE)
VALUES
('COM0001','BlueOrbit Tech','hello@blueorbit.example',9200000001,'Pune IT Park, Pune','INDIA','IT','GRADE A'),
('COM0002','Northwind Works','contact@northwind.example',9200000002,'Salt Lake, Kolkata','INDIA','NON-IT','GRADE B'),
('COM0003','Vertex Logic','jobs@vertexlogic.example',9200000003,'Austin, Texas','USA','IT','GRADE A'),
('COM0004','PixelCraft Labs','careers@pixelcraft.example',9200000004,'Seattle, Washington','USA','IT','GRADE A'),
('COM0005','Nimbus Systems','hr@nimbussystems.example',9200000005,'Toronto, Ontario','CANADA','IT','GRADE B');

INSERT INTO ADMIN
(ADM_ID, A_NAME, GENDER, A_EMAIL, A_CONTACT_INFO)
VALUES
('ADM0001','Rohan Mehta','M','rohan.mehta@dummy.dev',9300000001),
('ADM0002','Kavya Desai','F','kavya.desai@dummy.dev',9300000002),
('ADM0003','Dev Malhotra','M','dev.malhotra@dummy.dev',9300000003),
('ADM0004','Anaya Joshi','F','anaya.joshi@dummy.dev',9300000004),
('ADM0005','Reyansh Kapoor','M','reyansh.kapoor@dummy.dev',9300000005);

INSERT INTO SKILL
(SKILL_ID, S_NAME, S_DESCRIPTION, IMPROVEMENT)
VALUES
('SKI0001','C++','Programming language for systems and problem solving','Practice pointers, STL, and OOP'),
('SKI0002','C','Programming language for low-level logic building','Practice functions and file handling'),
('SKI0003','JAVA','Object-oriented programming language','Practice collections and multithreading'),
('SKI0004','PYTHON','General-purpose programming language','Practice data structures and modules'),
('SKI0005','JAVASCRIPT','Scripting language for web development','Practice DOM and async functions');

INSERT INTO QUESTION
(QUE_ID, TITLE, FILE_PATH, DIFFICULTY_LEVEL, TOTAL_SCORE, SKILL_ID)
VALUES
('QUE0001','Basic Output','questions/c/QUE0001.html','BEGINNER',10,'SKI0002'),
('QUE0002','OOP Concept','questions/cpp/QUE0002.html','MODERATE',30,'SKI0001'),
('QUE0003','Regex Match','questions/java/QUE0003.html','MODERATE',30,'SKI0003'),
('QUE0004','Advanced Logic','questions/python/QUE0004.html','EXPERT',50,'SKI0004'),
('QUE0005','Loops Practice','questions/js/QUE0005.html','BEGINNER',10,'SKI0005');

INSERT INTO ASSIGNMENT
(ASSI_ID, A_NAME, A_DESCRIPTION, A_STATUS, SKILL_ID, ADM_ID)
VALUES
('AS00001','C++ Basics','Array and object concepts','PUBLISH','SKI0001','ADM0001'),
('AS00002','C Basics','Function and file concepts','UN-PUBLISH','SKI0002','ADM0001'),
('AS00003','Java OOP','Inheritance and abstraction','PUBLISH','SKI0003','ADM0002'),
('AS00004','Java Threads','Multithreading basics','PUBLISH','SKI0003','ADM0004'),
('AS00005','Python Sets','Set operations and usage','UN-PUBLISH','SKI0004','ADM0005');

INSERT INTO CONTEST
(CON_ID, C_NAME, START_TIME_DATE, END_TIME_DATE, C_STATUS, ADM_ID, COM_ID)
VALUES
('CON0000001','BlueOrbit Hiring Challenge','2025-01-10 10:00:00','2025-01-10 13:00:00','PUBLISH',NULL,'COM0001'),
('CON0000002','Northwind Skill Test','2025-02-15 10:00:00','2025-02-15 13:00:00','PUBLISH',NULL,'COM0002'),
('CON0000003','Vertex Code Sprint','2025-03-05 10:00:00','2025-03-05 13:00:00','UN-PUBLISH',NULL,'COM0003'),
('CON0000004','Admin Mock Contest','2025-04-12 10:00:00','2025-04-12 13:00:00','UN-PUBLISH','ADM0001',NULL),
('CON0000005','Java Practice Contest','2025-05-20 10:00:00','2025-05-20 13:00:00','UN-PUBLISH','ADM0002',NULL);

INSERT INTO PROFILE
(DEV_ID, BIO, AVATAR, CURRENT_EDUCATION, YEAR_OF_GRADUATION, QUALIFICATION, TOTAL_SCORE)
VALUES
('DEV0001','Backend-focused learner',NULL,'BTECH','2023-06-01','BCA',2100),
('DEV0002','Competitive coding enthusiast',NULL,'BTECH','2024-06-01','12TH',1800),
('DEV0003','Problem solver and Java fan',NULL,'MCA','2023-06-01','BCA',1500),
('DEV0004','Interested in APIs and databases',NULL,'MTECH','2025-06-01','BTECH',2500),
('DEV0005','Frontend and scripting explorer',NULL,'MCA','2024-06-01','BCA',1700);

INSERT INTO CERTIFICATE
(TITLE, RANK, DEV_ID, CON_ID)
VALUES
('BlueOrbit Hiring Challenge',1,'DEV0001','CON0000001'),
('BlueOrbit Hiring Challenge',2,'DEV0003','CON0000001'),
('BlueOrbit Hiring Challenge',3,'DEV0004','CON0000001'),
('Northwind Skill Test',1,'DEV0002','CON0000002'),
('Northwind Skill Test',2,'DEV0005','CON0000002');

INSERT INTO JOB_INFORMATION
(SALARY, JOB_TITLE, ABOUT, ELIGIBILITY, TOTAL_INTAKE, CON_ID)
VALUES
(1200000,'Software Engineer','Strong problem solving and coding skills','BTECH,MCA',10,'CON0000001'),
(1500000,'Backend Developer','Database and API knowledge required','BTECH,MCA',8,'CON0000002'),
(800000,'Software Developer','Good programming fundamentals required','BTECH',12,'CON0000003');

INSERT INTO HOBBY
(H_NAME, DEV_ID)
VALUES
('Reading','DEV0001'),
('Gaming','DEV0002'),
('Music','DEV0003'),
('Coding','DEV0004'),
('Traveling','DEV0005');

INSERT INTO TESTCASE
(INPUT, QUE_ID, OUTPUT)
VALUES
('Input1','QUE0001','Output1'),
('Input2','QUE0001','Output2'),
('Input3','QUE0002','Output3'),
('Input4','QUE0003','Output4'),
('Input5','QUE0004','Output5');

INSERT INTO PRACTICE_ASSIGNMENT
(ASSI_ID, DEV_ID)
VALUES
('AS00001','DEV0001'),
('AS00002','DEV0001'),
('AS00003','DEV0002'),
('AS00004','DEV0005'),
('AS00005','DEV0004');

INSERT INTO CONTAINS
(SKILL_ID, DEV_ID, SCORE)
VALUES
('SKI0001','DEV0001',220),
('SKI0002','DEV0001',150),
('SKI0001','DEV0002',260),
('SKI0001','DEV0003',310),
('SKI0004','DEV0004',420),
('SKI0003','DEV0005',530);

INSERT INTO PARTICIPATE
(DEV_ID, CON_ID, SCORE, IS_RECRUITED)
VALUES
('DEV0001','CON0000001',300,TRUE),
('DEV0002','CON0000002',250,TRUE),
('DEV0003','CON0000001',200,FALSE),
('DEV0004','CON0000001',180,FALSE),
('DEV0005','CON0000002',220,TRUE);

INSERT INTO ASSIGN_IN
(QUE_ID, CON_ID)
VALUES
('QUE0001','CON0000001'),
('QUE0002','CON0000001'),
('QUE0003','CON0000002'),
('QUE0004','CON0000002'),
('QUE0005','CON0000003');

INSERT INTO QUE_ASSIGN_ASSIGNMENT
(QUE_ID, ASSI_ID)
VALUES
('QUE0001','AS00001'),
('QUE0002','AS00001'),
('QUE0003','AS00003'),
('QUE0004','AS00004'),
('QUE0005','AS00005');

INSERT INTO ATTEND_QUE_ASSIGNMENT
(DEV_ID, QUE_ID, ASSI_ID, STATUS)
VALUES
('DEV0001','QUE0003','AS00002','SOLVED'),
('DEV0002','QUE0001','AS00001','SOLVED'),
('DEV0003','QUE0002','AS00001','UNSOLVED'),
('DEV0004','QUE0005','AS00005','SOLVED'),
('DEV0005','QUE0004','AS00004','UNSOLVED');

INSERT INTO ATTEND_TESTCASE_ASSIGNMENT
(DEV_ID, QUE_ID, ASSI_ID, INPUT, STATUS)
VALUES
('DEV0001','QUE0002','AS00002','Input3','PASS'),
('DEV0002','QUE0001','AS00001','Input1','PASS'),
('DEV0003','QUE0002','AS00001','Input3','FAIL'),
('DEV0004','QUE0004','AS00005','Input5','PASS'),
('DEV0005','QUE0003','AS00004','Input4','FAIL');

INSERT INTO ATTEND_QUE_CONTEST
(DEV_ID, QUE_ID, CON_ID, STATUS)
VALUES
('DEV0001','QUE0001','CON0000001','COMPLETE'),
('DEV0002','QUE0003','CON0000002','COMPLETE'),
('DEV0003','QUE0002','CON0000001','INCOMPLETE'),
('DEV0004','QUE0001','CON0000001','COMPLETE'),
('DEV0005','QUE0004','CON0000002','INCOMPLETE');

INSERT INTO ATTEND_TESTCASE_CONTEST
(DEV_ID, QUE_ID, CON_ID, INPUT, STATUS)
VALUES
('DEV0001','QUE0001','CON0000001','Input1','PASS'),
('DEV0002','QUE0002','CON0000002','Input3','PASS'),
('DEV0003','QUE0002','CON0000001','Input3','FAIL'),
('DEV0004','QUE0001','CON0000001','Input1','PASS'),
('DEV0005','QUE0003','CON0000002','Input4','FAIL');
