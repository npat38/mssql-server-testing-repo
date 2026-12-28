import { Routes } from '@angular/router';
import { Details } from './details';
import { Home } from './home';

export const routes: Routes = [
    { path: '', component: Home },
    { path: 'details', component: Details },
];
