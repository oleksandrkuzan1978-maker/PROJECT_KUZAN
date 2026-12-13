// Initialize the application database

const databaseName = process.env.MONGO_DATABASE;
const collectionName = process.env.MONGO_COLLECTION;

const applicationDb = db.getSiblingDB(databaseName);


// Create the application user

applicationDb.createUser({
    user: process.env.MONGO_USER,
    pwd: process.env.MONGO_PASSWORD,

    roles: [
        {
            role: "readWrite",
            db: databaseName
        }
    ]
});


// Create the search history collection

applicationDb.createCollection(collectionName);


// Create an index for recent searches

applicationDb
    .getCollection(collectionName)
    .createIndex({
        created_at: -1
    });


// Initialization completed

print("MongoDB initialization completed.");