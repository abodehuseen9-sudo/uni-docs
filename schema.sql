-- =============================================================================
-- AI-Based Intelligent Administrative Document Automation System for Universities
-- Database Schema: MySQL 8.0+
-- =============================================================================

CREATE DATABASE IF NOT EXISTS `university_docs`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `university_docs`;

-- -----------------------------------------------------------------------------
-- 1. users Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `users` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `full_name` VARCHAR(120) NULL,
  `username` VARCHAR(80) NOT NULL UNIQUE,
  `email` VARCHAR(120) NOT NULL UNIQUE,
  `password_hash` VARCHAR(256) NOT NULL,
  `role` VARCHAR(20) NOT NULL DEFAULT 'staff' COMMENT 'admin or staff',
  `department` VARCHAR(100) NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'approved' COMMENT 'pending, approved, rejected',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `profile_image` VARCHAR(255) NULL,
  `reset_token` VARCHAR(255) NULL,
  `reset_token_expiry` DATETIME NULL,
  INDEX `idx_users_role` (`role`),
  INDEX `idx_users_department` (`department`),
  INDEX `idx_users_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 2. categories Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `categories` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `name` VARCHAR(100) NOT NULL UNIQUE,
  `name_ar` VARCHAR(100) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 3. documents Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `documents` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `title` VARCHAR(255) NOT NULL,
  `document_number` VARCHAR(100) NULL,
  `document_date` DATE NULL,
  `category_id` INT NULL,
  `department` VARCHAR(100) NULL,
  `file_path` VARCHAR(512) NULL,
  `uploader_id` INT NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `extracted_text` LONGTEXT NULL,
  `keywords` VARCHAR(512) NULL,
  `status` VARCHAR(50) NOT NULL DEFAULT 'Pending',
  `sender` VARCHAR(200) NULL,
  `recipient` VARCHAR(200) NULL,
  `subject` VARCHAR(255) NULL,
  `confidence_score` FLOAT NULL,
  INDEX `idx_documents_category` (`category_id`),
  INDEX `idx_documents_uploader` (`uploader_id`),
  INDEX `idx_documents_dept` (`department`),
  INDEX `idx_documents_date` (`document_date`),
  INDEX `idx_documents_number` (`document_number`),
  INDEX `idx_documents_status` (`status`),
  CONSTRAINT `fk_docs_category` FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_docs_uploader` FOREIGN KEY (`uploader_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 4. workflow Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `workflow` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `document_id` INT NOT NULL,
  `assigned_user_id` INT NULL,
  `status` VARCHAR(50) NOT NULL DEFAULT 'Pending' COMMENT 'Pending, Under Review, Approved, Rejected',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `notes` TEXT NULL,
  INDEX `idx_workflow_doc` (`document_id`),
  INDEX `idx_workflow_user` (`assigned_user_id`),
  INDEX `idx_workflow_status` (`status`),
  CONSTRAINT `fk_wf_doc` FOREIGN KEY (`document_id`) REFERENCES `documents` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_wf_user` FOREIGN KEY (`assigned_user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 5. document_history Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `document_history` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `document_id` INT NOT NULL,
  `action` VARCHAR(100) NOT NULL,
  `user_id` INT NULL,
  `timestamp` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `details` TEXT NULL,
  INDEX `idx_history_doc` (`document_id`),
  INDEX `idx_history_user` (`user_id`),
  INDEX `idx_history_time` (`timestamp`),
  CONSTRAINT `fk_dh_doc` FOREIGN KEY (`document_id`) REFERENCES `documents` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_dh_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 6. generated_documents Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `generated_documents` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `title` VARCHAR(255) NOT NULL,
  `template_type` VARCHAR(100) NOT NULL,
  `content_json` MEDIUMTEXT NULL,
  `file_path` VARCHAR(512) NULL,
  `creator_id` INT NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `status` VARCHAR(50) NOT NULL DEFAULT 'Draft',
  INDEX `idx_gen_creator` (`creator_id`),
  INDEX `idx_gen_type` (`template_type`),
  CONSTRAINT `fk_gen_creator` FOREIGN KEY (`creator_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- Default Seed Categories
-- -----------------------------------------------------------------------------
INSERT INTO `categories` (`id`, `name`, `name_ar`) VALUES
(1, 'Official Correspondence', 'المراسلات الرسمية'),
(2, 'Administrative Requests', 'الطلبات الإدارية'),
(3, 'Meeting Minutes', 'محاضر الاجتماعات'),
(4, 'Academic Documents', 'الوثائق الأكاديمية'),
(5, 'Human Resources Documents', 'وثائق الموارد البشرية'),
(6, 'Financial Documents', 'الوثائق المالية')
ON DUPLICATE KEY UPDATE `name` = VALUES(`name`), `name_ar` = VALUES(`name_ar`);

