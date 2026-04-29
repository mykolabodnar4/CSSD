const express = require('express');
const app = express();
const mongoose = require('mongoose');
const commentRouter = require('./routes/comment');

mongoose.connect('mongodb://localhost:27017/mydatabase', { useNewUrlParser: true, useUnifiedTopology: true });

app.use(express.json());
app.use('/comments', commentRouter);

const port = 3000;
app.listen(port, () => {
  console.log(`Server started on port ${port}`);
});
