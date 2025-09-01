-- MySQL dump 10.13  Distrib 8.0.42, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: sistema_advocacia
-- ------------------------------------------------------
-- Server version	8.0.42

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `bairros`
--

DROP TABLE IF EXISTS `bairros`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `bairros` (
  `id` int NOT NULL AUTO_INCREMENT,
  `nome_bairro` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nome_bairro` (`nome_bairro`)
) ENGINE=InnoDB AUTO_INCREMENT=68 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `bairros`
--

LOCK TABLES `bairros` WRITE;
/*!40000 ALTER TABLE `bairros` DISABLE KEYS */;
INSERT INTO `bairros` VALUES (1,'Acácio Figueiredo'),(2,'Alto Branco'),(3,'Bairro das Cidades'),(4,'Bela Vista'),(5,'Bodocongó'),(6,'Castelo Branco'),(7,'Catolé'),(8,'Centenário'),(9,'Cidades vizinha'),(10,'Colinas do Sol (Malvinas)'),(11,'Conjunto Chico Mendes (Malvinas)'),(12,'Conjunto Cinza (Três Irmãs)'),(13,'Conjunto Mariz (Malvinas)'),(14,'Conjunto Severino Cabral (Bodocongó)'),(15,'Cruzeiro'),(16,'Cuités'),(18,'Distrito de Catolé'),(19,'Distrito dos Mecânicos'),(17,'Distrito Industrial'),(22,'Galante'),(20,'Glória I (Nova Brasília)'),(21,'Glória II (Nova Brasília)'),(23,'Inácio Andrade'),(24,'Itararé'),(25,'Jardim América (Nova Brasília)'),(26,'Jardim Bellagio (Três Irmãs)'),(27,'Jardim da Vitória (Cruzeiro)'),(28,'Jardim Europa (Nova Brasília)'),(29,'Jardim Menezes (Alto Branco)'),(30,'Jardim Paulistano'),(31,'Jardim Vitória (Novo Horizonte)'),(32,'Jardim Walnyza (Velame)'),(33,'José Pinheiro'),(34,'Juracy Palhano (Nações)'),(35,'Liberdade'),(36,'Ligeiro'),(37,'Louzeiro'),(38,'Major Veneziano'),(39,'Malvinas'),(40,'Marinho'),(41,'Mirante'),(42,'Monte Castelo'),(43,'Monte Santo'),(44,'Nações'),(45,'Nova Brasília'),(46,'Novo Araxá (Araxá)'),(47,'Novo Cruzeiro'),(48,'Novo Horizonte'),(49,'Olimpico'),(50,'Padre Zé'),(51,'Palmeira'),(52,'Pedregal'),(53,'Portal Campina'),(54,'Prata'),(55,'Ramadinha'),(56,'Santa Rosa'),(57,'Santo Antônio'),(58,'São Januário (Bodocongó)'),(59,'São José'),(60,'São José da Mata'),(61,'Serrotão'),(62,'Tambor'),(63,'Três Irmãs'),(64,'Universitário'),(65,'Velame'),(66,'Vila Olímpia (Cuités)'),(67,'Zepa');
/*!40000 ALTER TABLE `bairros` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultas`
--

DROP TABLE IF EXISTS `consultas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultas` (
  `id` int NOT NULL AUTO_INCREMENT,
  `id_paciente` int NOT NULL,
  `data_hora` datetime NOT NULL,
  `descricao` text,
  PRIMARY KEY (`id`),
  KEY `id_paciente` (`id_paciente`),
  CONSTRAINT `consultas_ibfk_1` FOREIGN KEY (`id_paciente`) REFERENCES `pacientes` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultas`
--

LOCK TABLES `consultas` WRITE;
/*!40000 ALTER TABLE `consultas` DISABLE KEYS */;
/*!40000 ALTER TABLE `consultas` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `especialidades`
--

DROP TABLE IF EXISTS `especialidades`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `especialidades` (
  `id` int NOT NULL AUTO_INCREMENT,
  `nome_especialidade` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nome_especialidade` (`nome_especialidade`)
) ENGINE=InnoDB AUTO_INCREMENT=56 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `especialidades`
--

LOCK TABLES `especialidades` WRITE;
/*!40000 ALTER TABLE `especialidades` DISABLE KEYS */;
INSERT INTO `especialidades` VALUES (53,'Acupuntura'),(1,'Alergia e Imunologia'),(2,'Anestesiologia'),(3,'Angiologia'),(4,'Cancerologia (Oncologia Clínica)'),(5,'Cardiologia'),(6,'Cirurgia Cardiovascular'),(7,'Cirurgia da Mão'),(8,'Cirurgia de Cabeça e Pescoço'),(9,'Cirurgia do Aparelho Digestivo'),(10,'Cirurgia Geral'),(11,'Cirurgia Pediátrica'),(12,'Cirurgia Plástica'),(13,'Cirurgia Torácica'),(14,'Cirurgia Vascular'),(15,'Clínica Médica (Medicina Interna)'),(16,'Coloproctologia'),(17,'Dermatologia'),(54,'Dor (Medicina da Dor)'),(18,'Endocrinologia e Metabologia'),(19,'Endoscopia'),(20,'Gastroenterologia'),(21,'Genética Médica'),(22,'Geriatria'),(23,'Ginecologia e Obstetrícia'),(24,'Hematologia e Hemoterapia'),(25,'Homeopatia'),(26,'Infectologia'),(27,'Mastologia'),(55,'Medicina de Emergência'),(28,'Medicina de Família e Comunidade'),(30,'Medicina de Tráfego'),(29,'Medicina do Trabalho'),(31,'Medicina Esportiva'),(32,'Medicina Física e Reabilitação (Fisiatria)'),(33,'Medicina Intensiva'),(34,'Medicina Legal e Perícia Médica'),(35,'Medicina Nuclear'),(36,'Medicina Preventiva e Social'),(37,'Nefrologia'),(38,'Neurocirurgia'),(39,'Neurologia'),(40,'Nutrologia'),(41,'Oftalmologia'),(42,'Ortopedia e Traumatologia'),(43,'Otorrinolaringologia'),(44,'Patologia'),(45,'Patologia Clínica / Medicina Laboratorial'),(46,'Pediatria'),(47,'Pneumologia'),(48,'Psiquiatria'),(49,'Radiologia e Diagnóstico por Imagem'),(50,'Radioterapia'),(51,'Reumatologia'),(52,'Urologia');
/*!40000 ALTER TABLE `especialidades` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `pacientes`
--

DROP TABLE IF EXISTS `pacientes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `pacientes` (
  `id` int NOT NULL AUTO_INCREMENT,
  `nome_completo` varchar(255) NOT NULL,
  `data_nascimento` date DEFAULT NULL,
  `data_cadastro` date DEFAULT NULL,
  `cpf` varchar(14) DEFAULT NULL,
  `nome_mae` varchar(255) DEFAULT NULL,
  `telefone` varchar(20) DEFAULT NULL,
  `rua` varchar(255) DEFAULT NULL,
  `numero` varchar(10) DEFAULT NULL,
  `bairro` varchar(255) DEFAULT NULL,
  `cartao_sus` varchar(20) DEFAULT NULL,
  `titulo_eleitor` varchar(20) DEFAULT NULL,
  `zona` varchar(10) DEFAULT NULL,
  `secao` varchar(10) DEFAULT NULL,
  `especialidade` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `cpf` (`cpf`),
  KEY `especialidade` (`especialidade`),
  KEY `bairro` (`bairro`),
  CONSTRAINT `pacientes_ibfk_1` FOREIGN KEY (`especialidade`) REFERENCES `especialidades` (`nome_especialidade`),
  CONSTRAINT `pacientes_ibfk_2` FOREIGN KEY (`bairro`) REFERENCES `bairros` (`nome_bairro`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `pacientes`
--

LOCK TABLES `pacientes` WRITE;
/*!40000 ALTER TABLE `pacientes` DISABLE KEYS */;
INSERT INTO `pacientes` VALUES (1,'João da Silva Sauro','1985-04-15','2025-08-14','11122233344','Maria da Silva Sauro','(83) 98877-6655','Rua das Flores','123','Catolé','123456789012345','9876543210','001','010','Cardiologia'),(2,'Maria Oliveira Clementina','1992-09-20','2025-08-10','22233344455','Ana Oliveira Clementina','(83) 99988-7766','Avenida Brasil','456','Liberdade','234567890123456','8765432109','002','020','Clínica Médica (Medicina Interna)'),(3,'Pedro Santos Aguiar','1970-01-30','2025-07-25','33344455566','Joana Santos Aguiar','(83) 98765-4321','Rua do Sol','78A','Alto Branco','345678901234567','7654321098','001','030','Ortopedia e Traumatologia'),(4,'Ana Costa Medeiros','2001-11-05','2025-08-15','44455566677','Carla Costa Medeiros','(83) 99876-5432','Travessa da Lua','99','Prata','456789012345678','6543210987','003','040','Dermatologia'),(5,'Lucas Pereira Lima','1965-06-18','2025-06-01','55566677788','Lúcia Pereira Lima','(83) 98888-9999','Alameda dos Anjos','S/N','Bodocongó','567890123456789','5432109876','002','050','Geriatria');
/*!40000 ALTER TABLE `pacientes` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `usuarios`
--

DROP TABLE IF EXISTS `usuarios`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `usuarios` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(255) NOT NULL,
  `password` varchar(255) NOT NULL,
  `role` enum('user','admin','super_admin') NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `usuarios`
--

LOCK TABLES `usuarios` WRITE;
/*!40000 ALTER TABLE `usuarios` DISABLE KEYS */;
INSERT INTO `usuarios` VALUES (1,'admin','admin','super_admin');
/*!40000 ALTER TABLE `usuarios` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2025-08-15 16:15:03
