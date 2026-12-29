import { Component, ElementRef, ViewChild } from '@angular/core';

@Component({
  selector: 'app-details',
  styleUrl: './details.css',
  templateUrl: './details.html',
})
export class Details {

  testingOutFunction(){
    console.log("i am testing out this function");
  }
  
  @ViewChild('employeeId') employeeId:ElementRef | undefined;
  
  getEmployeeDetails(user_id: HTMLElement){
    user_id.innerHTML = "Employee ID: 12345";
    console.log("I am in this function");
  }
}

