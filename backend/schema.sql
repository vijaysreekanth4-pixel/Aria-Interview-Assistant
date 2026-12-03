-- AI-Powered Interview Assistant: MySQL schema (the backend also creates these tables automatically)
CREATE DATABASE IF NOT EXISTS aria CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE aria;

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	full_name VARCHAR(120) NOT NULL, 
	username VARCHAR(40) NOT NULL, 
	email VARCHAR(190) NOT NULL, 
	phone VARCHAR(20), 
	password_hash VARCHAR(100) NOT NULL, 
	`role` ENUM('candidate','hr') NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE UNIQUE INDEX ix_users_username ON users (username);

CREATE TABLE jobs (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	domain VARCHAR(60) NOT NULL, 
	title VARCHAR(160) NOT NULL, 
	description TEXT NOT NULL, 
	skills JSON NOT NULL, 
	level VARCHAR(20) NOT NULL, 
	num_questions INTEGER NOT NULL, 
	created_by INTEGER, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(created_by) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE interviews (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	job_id INTEGER NOT NULL, 
	candidate_email VARCHAR(190) NOT NULL, 
	candidate_name VARCHAR(120) NOT NULL, 
	resume_text LONGTEXT NOT NULL, 
	status ENUM('invited','in_progress','completed') NOT NULL, 
	user_id INTEGER, 
	pending_question JSON, 
	report JSON, 
	created_at DATETIME NOT NULL, 
	started_at DATETIME, 
	completed_at DATETIME, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_job_candidate UNIQUE (job_id, candidate_email), 
	FOREIGN KEY(job_id) REFERENCES jobs (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_interviews_candidate_email ON interviews (candidate_email);
CREATE INDEX ix_interviews_job_id ON interviews (job_id);

CREATE TABLE turns (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	interview_id INTEGER NOT NULL, 
	idx INTEGER NOT NULL, 
	question TEXT NOT NULL, 
	focus VARCHAR(120) NOT NULL, 
	expected_answer TEXT NOT NULL, 
	answer TEXT NOT NULL, 
	mode VARCHAR(10) NOT NULL, 
	fillers INTEGER NOT NULL, 
	words INTEGER NOT NULL, 
	verdict VARCHAR(20) NOT NULL, 
	correctness INTEGER NOT NULL, 
	feedback TEXT NOT NULL, 
	ideal_answer TEXT NOT NULL, 
	grammar JSON NOT NULL, 
	fluency INTEGER NOT NULL, 
	rubric JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(interview_id) REFERENCES interviews (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_turns_interview_id ON turns (interview_id);
