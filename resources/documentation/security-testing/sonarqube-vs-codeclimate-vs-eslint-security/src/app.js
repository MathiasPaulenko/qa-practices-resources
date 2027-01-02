const express = require('express');
const userRoutes = require('./routes/user-routes');
const reportRoutes = require('./routes/report-routes');

const app = express();
app.use(express.json());
app.use('/users', userRoutes);
app.use('/reports', reportRoutes);

app.listen(3000, () => {
  console.log('fixture listening on port 3000');
});
