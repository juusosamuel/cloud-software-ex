require('dotenv').config();

const dbConfig = {
  host: process.env.POSTGRES_HOST || 'localhost',
  username: process.env.POSTGRES_USER || 'myuser',
  password: process.env.POSTGRES_PASSWORD || 'mypassword',
  database: process.env.POSTGRES_DB || 'myappdb',
  port: process.env.DB_PORT || 5432,
  dialect: 'postgres',
  logging: false
};

// Export single config for application use
module.exports = dbConfig;